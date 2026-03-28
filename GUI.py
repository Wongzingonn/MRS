# Streamlit GUI for the AI Movie Recommendation System

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import csv
import os
from datetime import datetime, timedelta

# Import all classes from MRS.py
from MRS import (
    Movie, User, BasicSubscriptionUser, PremiumSubscriptionUser,
    RecommendationEngine, MRS, DATA_DIR
)

#  Admin key for admin console access
ADMIN_KEY = "admin123"

# Load MRS system and cache it in session state
def get_system():
    # Load the MRS system once and store it in session state
    if "system" not in st.session_state:
        system = MRS()
        system.loadData()
        st.session_state.system = system
    return st.session_state.system

# Save a new viewing record to CSV 
def save_viewing_to_csv(user_id, movie_id, rating, date, comment):
    path = os.path.join(DATA_DIR, "viewing_history.csv")
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([user_id, movie_id, rating, date, comment])

# Save a new user to CSV 
def save_user_to_csv(user_id, name, birth_date, nation, payment, sub_id, sub_date, sub_type, plan, due_date):
    path = os.path.join(DATA_DIR, "users.csv")
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([user_id, name, birth_date, nation, payment, sub_id, sub_date, sub_type, plan, due_date])

# Save full movies list to CSV (for admin edits)
def save_all_movies_to_csv(movies):
    path = os.path.join(DATA_DIR, "movies.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Name", "Type", "Description", "Rating", "Duration", "ReleaseDate"])
        for m in movies:
            writer.writerow([m.movie_id, m.name, m.genre, m.description, m.rating, m.duration, m.release_date])


# Login / Register
def page_login():
    st.title("🎬 AI Movie Recommendation System")
    st.subheader("Welcome! Please login or register to continue.")

    system = get_system()

    tab_login, tab_register = st.tabs(["🔑 Login", "📝 Register"])

    # Login
    with tab_login:
        st.markdown("### User Login")
        uid = st.text_input("User ID (e.g. U001)", key="login_uid").strip().upper()
        name = st.text_input("Name", key="login_name").strip()

        if st.button("Login as User", use_container_width=True):
            if uid in system.users and system.users[uid].name.lower() == name.lower():
                st.session_state.logged_in = True
                st.session_state.user_id = uid
                st.session_state.role = "user"
                st.rerun()
            else:
                st.error("Invalid User ID or Name.")

        st.divider()

        st.markdown("### Admin Access")
        admin_key = st.text_input("Admin Key", type="password", key="admin_key")
        if st.button("Login as Admin", use_container_width=True):
            if admin_key == ADMIN_KEY:
                st.session_state.logged_in = True
                st.session_state.role = "admin"
                st.rerun()
            else:
                st.error("Invalid admin key.")

    # Register
    with tab_register:
        st.markdown("### New User Registration")
        reg_name = st.text_input("Full Name", key="reg_name")
        reg_birth = st.date_input("Birth Date", value=datetime(2000, 1, 1), key="reg_birth")
        reg_nation = st.text_input("Nation", key="reg_nation")
        reg_payment = st.selectbox("Payment Method", ["Credit Card", "PayPal", "Debit Card"], key="reg_pay")
        reg_sub_type = st.selectbox("Subscription Type", ["Basic", "Premium"], key="reg_sub")
        reg_plan = st.selectbox("Subscription Plan", ["Monthly", "Annual"], key="reg_plan")

        if st.button("Register", use_container_width=True):
            if not reg_name or not reg_nation:
                st.error("Please fill in all fields.")
            else:
                # Auto-generate next user ID
                next_num = len(system.users) + 1
                new_id = f"U{next_num:03d}"
                today = datetime.now().strftime("%Y-%m-%d")
                sub_id = f"SUB{next_num:03d}"
                days = 30 if reg_plan == "Monthly" else 365
                due_date = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
                birth_str = reg_birth.strftime("%Y-%m-%d")

                # Create user object
                if reg_sub_type == "Premium":
                    new_user = PremiumSubscriptionUser(
                        new_id, reg_name, birth_str, reg_nation,
                        reg_payment, sub_id, today, reg_plan, due_date)
                else:
                    new_user = BasicSubscriptionUser(
                        new_id, reg_name, birth_str, reg_nation,
                        reg_payment, sub_id, today, reg_plan, due_date)

                system.users[new_id] = new_user
                save_user_to_csv(new_id, reg_name, birth_str, reg_nation, reg_payment, sub_id, today, reg_sub_type, reg_plan, due_date)

                st.success(f"Registration successful! Your User ID is **{new_id}** and Name is **{reg_name}**. Please use these to login.")

# User Dashboard
def page_user_dashboard():
    system = get_system()
    user = system.users[st.session_state.user_id]
    sub_type = "Premium" if isinstance(user, PremiumSubscriptionUser) else "Basic"

    # Sidebar
    st.sidebar.title(f"👤 {user.name}")
    st.sidebar.caption(f"ID: {user.user_id} | {sub_type}")
    if st.sidebar.button("🚪 Logout"):
        for key in ["logged_in", "user_id", "role"]:
            st.session_state.pop(key, None)
        st.rerun()

    menu = st.sidebar.radio("Navigation", [
        "🏠 Dashboard",
        "🎬 Browse & Rate Movies",
        "🔍 Search Movies",
        "📊 My History & Ratings"
    ])

    # Dashboard
    if menu == "🏠 Dashboard":
        st.title("🏠 Dashboard")
        st.markdown(f"Welcome back, **{user.name}**!")

        # Top-N recommendations
        st.subheader("🎯 Top Recommended Movies For You")
        top_n = st.slider("Number of recommendations", 3, 10, 5)
        recs = system.engine.recommendMovieToUser(user, system.movies, top_n=top_n)
        preferred = system.engine.analyzeUserPreference(user)

        if preferred:
            st.info(f"Your preferred genres: **{', '.join(preferred)}**")
        else:
            st.info("No watch history yet. Recommendations are based on overall top ratings.")

        if recs:
            rec_data = []
            for m in recs:
                rec_data.append({
                    "Title": m.name,
                    "Genre": m.genre,
                    "Avg Rating": round(m.getAverageRating(), 1),
                    "Duration (min)": m.duration,
                    "Release Date": m.release_date
                })
            st.table(pd.DataFrame(rec_data))
        else:
            st.warning("No recommendations available.")

        st.divider()

        # Trending movies & popular genres
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("🔥 Trending Movies")
            trending = system.engine.getTop3TrendingMovies(system.movies)
            for i, m in enumerate(trending, 1):
                st.markdown(f"**{i}. {m.name}** ({m.genre}) — {m.view_count} views, ⭐ {m.getAverageRating():.1f}")

        with col2:
            st.subheader("📈 Popular Genres")
            top_genre, genre_views = system.engine.getMostPopularGenre(system.movies)
            if genre_views:
                # Bar chart for genre popularity
                fig, ax = plt.subplots(figsize=(5, 3))
                genres = list(genre_views.keys())
                views = list(genre_views.values())
                colors = ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7"]
                ax.barh(genres, views, color=colors[:len(genres)])
                ax.set_xlabel("Total Views")
                ax.set_title("Genre Popularity")
                plt.tight_layout()
                st.pyplot(fig)

        st.divider()

        # Bar chart: Top rated movies
        st.subheader("⭐ Top Rated Movies")
        sorted_movies = sorted(system.movies, key=lambda m: m.getAverageRating(), reverse=True)[:8]
        fig2, ax2 = plt.subplots(figsize=(8, 4))
        names = [m.name for m in sorted_movies]
        ratings = [m.getAverageRating() for m in sorted_movies]
        bar_colors = ["#FF6B6B", "#FF8E53", "#FECA57", "#48DBFB", "#0ABDE3", "#10AC84", "#5F27CD", "#EE5A24"]
        ax2.bar(names, ratings, color=bar_colors[:len(names)])
        ax2.set_ylabel("Average Rating")
        ax2.set_ylim(0, 5.5)
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        st.pyplot(fig2)

    # Browse & Rate Movies
    elif menu == "🎬 Browse & Rate Movies":
        st.title("🎬 Browse & Rate Movies")
        st.markdown("Select a movie you haven't watched yet, rate it, and it will be added to your history.")

        # Get unwatched movies
        watched_ids = {e["movie"].movie_id for e in user.viewing_history}
        unwatched = [m for m in system.movies if m.movie_id not in watched_ids]

        if not unwatched:
            st.success("🎉 You have watched all available movies!")
        else:
            # Movie selection
            movie_options = {f"{m.name} ({m.genre}) — ⭐ {m.getAverageRating():.1f}": m for m in unwatched}
            selected_name = st.selectbox("Choose a movie to watch", list(movie_options.keys()))
            selected_movie = movie_options[selected_name]

            st.markdown(f"**Description:** {selected_movie.description}")
            st.markdown(f"**Duration:** {selected_movie.duration} min | **Released:** {selected_movie.release_date}")

            # Rating input
            rating = st.slider("Your Rating", 1.0, 5.0, 3.0, 0.5)
            comment = st.text_input("Comment (optional)", "Watched via MRS app")

            if st.button("✅ Watch & Rate This Movie", use_container_width=True):
                today = datetime.now().strftime("%Y-%m-%d")
                user.watchMovie(selected_movie, today, rating, comment)
                save_viewing_to_csv(user.user_id, selected_movie.movie_id, rating, today, comment)
                st.success(f"✓ You watched **{selected_movie.name}** and rated it **{rating}**!")
                st.balloons()
                st.rerun()

    # Search Movies 
    elif menu == "🔍 Search Movies":
        st.title("🔍 Search Movies")
        st.markdown("Search by title keyword, genre, or release year.")

        col1, col2, col3 = st.columns(3)
        with col1:
            search_title = st.text_input("Title keyword", key="s_title")
        with col2:
            all_genres = sorted(set(m.genre for m in system.movies))
            search_genre = st.selectbox("Genre", ["All"] + all_genres, key="s_genre")
        with col3:
            all_years = sorted(set(m.release_date[:4] for m in system.movies))
            search_year = st.selectbox("Release Year", ["All"] + all_years, key="s_year")

        # Filter movies based on search criteria
        results = system.movies
        if search_title:
            results = [m for m in results if search_title.lower() in m.name.lower()]
        if search_genre != "All":
            results = [m for m in results if m.genre == search_genre]
        if search_year != "All":
            results = [m for m in results if m.release_date.startswith(search_year)]

        st.markdown(f"**{len(results)}** movie(s) found")

        if results:
            search_data = []
            for m in results:
                search_data.append({
                    "ID": m.movie_id,
                    "Title": m.name,
                    "Genre": m.genre,
                    "Year": m.release_date[:4],
                    "Avg Rating": round(m.getAverageRating(), 1),
                    "Duration (min)": m.duration
                })
            st.dataframe(pd.DataFrame(search_data), use_container_width=True)

    # History & Ratings
    elif menu == "📊 My History & Ratings":
        st.title("📊 My Watch History & Ratings")

        if not user.viewing_history:
            st.info("You haven't watched any movies yet. Go to 'Browse & Rate' to start!")
        else:
            # Tabular viewing history
            history_data = []
            for entry in user.viewing_history:
                m = entry["movie"]
                history_data.append({
                    "Movie": m.name,
                    "Genre": m.genre,
                    "Your Rating": entry["rating"] if entry["rating"] else "N/A",
                    "Date Watched": entry["date"],
                    "Comment": entry["comment"] if entry["comment"] else ""
                })
            st.dataframe(pd.DataFrame(history_data), use_container_width=True)

            st.divider()

            # Visualization: user's ratings bar chart
            st.subheader("📊 Your Ratings Visualization")
            rated_entries = [e for e in user.viewing_history if e["rating"]]
            if rated_entries:
                fig, ax = plt.subplots(figsize=(8, 4))
                movie_names = [e["movie"].name for e in rated_entries]
                ratings = [e["rating"] for e in rated_entries]
                colors = plt.cm.viridis([r / 5.0 for r in ratings])
                ax.barh(movie_names, ratings, color=colors)
                ax.set_xlabel("Your Rating")
                ax.set_xlim(0, 5.5)
                ax.set_title(f"{user.name}'s Movie Ratings")
                plt.tight_layout()
                st.pyplot(fig)

            st.divider()

            # Genre distribution pie chart
            st.subheader("🎭 Your Genre Distribution")
            genre_count = {}
            for entry in user.viewing_history:
                g = entry["movie"].genre
                genre_count[g] = genre_count.get(g, 0) + 1
            if genre_count:
                fig3, ax3 = plt.subplots(figsize=(5, 5))
                ax3.pie(genre_count.values(), labels=genre_count.keys(), autopct="%1.0f%%", startangle=140, colors=["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7"])
                ax3.set_title(f"{user.name}'s Genre Preferences")
                st.pyplot(fig3)

# Admin Console
def page_admin_console():
    system = get_system()

    st.sidebar.title("🔧 Admin Console")
    if st.sidebar.button("🚪 Logout"):
        for key in ["logged_in", "user_id", "role"]:
            st.session_state.pop(key, None)
        st.rerun()

    admin_menu = st.sidebar.radio("Admin Menu", [
        "📊 Engagement Analytics",
        "🎬 Movie Management"
    ])

    # Engagement Analytics
    if admin_menu == "📊 Engagement Analytics":
        st.title("📊 Engagement Analytics")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Movies", len(system.movies))
        with col2:
            st.metric("Total Users", len(system.users))
        with col3:
            total_watches = sum(len(u.viewing_history) for u in system.users.values())
            st.metric("Total Watch Events", total_watches)

        st.divider()

        # Most watched movies
        st.subheader("🔥 Most Watched Movies")
        most_watched = sorted(system.movies, key=lambda m: m.view_count, reverse=True)[:10]
        mw_data = []
        for m in most_watched:
            mw_data.append({
                "Title": m.name,
                "Genre": m.genre,
                "Views": m.view_count,
                "Avg Rating": round(m.getAverageRating(), 1)
            })
        st.dataframe(pd.DataFrame(mw_data), use_container_width=True)

        # Bar chart: most watched
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar([m.name for m in most_watched[:8]], [m.view_count for m in most_watched[:8]], color=["#FF6B6B", "#FF8E53", "#FECA57", "#48DBFB", "#0ABDE3", "#10AC84", "#5F27CD", "#EE5A24"])
        ax.set_ylabel("View Count")
        ax.set_title("Most Watched Movies")
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        st.pyplot(fig)

        st.divider()

        # Top active users (by watch count)
        st.subheader("👥 Top Active Users (by Watch Count)")
        user_activity = []
        for uid, u in system.users.items():
            sub_type = "Premium" if isinstance(u, PremiumSubscriptionUser) else "Basic"
            user_activity.append({
                "User ID": uid,
                "Name": u.name,
                "Subscription": sub_type,
                "Movies Watched": len(u.viewing_history)
            })
        user_activity.sort(key=lambda x: x["Movies Watched"], reverse=True)
        st.dataframe(pd.DataFrame(user_activity), use_container_width=True)

        st.divider()

        # Trending movie list
        st.subheader("📈 Trending Movies")
        trending = sorted(system.movies, key=lambda m: (m.view_count, m.getAverageRating()), reverse=True)[:5]
        for i, m in enumerate(trending, 1):
            st.markdown(f"**{i}. {m.name}** ({m.genre}) — Views: {m.view_count} | ⭐ {m.getAverageRating():.1f}")

        st.divider()

        # Genre breakdown
        st.subheader("🎭 Genre Breakdown")
        top_genre, genre_views = system.engine.getMostPopularGenre(system.movies)
        fig2, ax2 = plt.subplots(figsize=(6, 4))
        sorted_gv = sorted(genre_views.items(), key=lambda x: x[1], reverse=True)
        ax2.barh([g[0] for g in sorted_gv], [g[1] for g in sorted_gv], color=["#FF6B6B", "#4ECDC4", "#45B7D1"])
        ax2.set_xlabel("Total Views")
        ax2.set_title(f"Genre Popularity (Most Popular: {top_genre})")
        plt.tight_layout()
        st.pyplot(fig2)

    # Movie Management
    elif admin_menu == "🎬 Movie Management":
        st.title("🎬 Movie Database Management")

        tab_view, tab_add, tab_edit, tab_delete = st.tabs([
            "📋 View All", "➕ Add Movie", "✏️ Edit Movie", "🗑️ Remove Movie"
        ])

        # View all movies
        with tab_view:
            st.subheader("All Movies in Database")
            movie_data = []
            for m in system.movies:
                movie_data.append({
                    "ID": m.movie_id,
                    "Title": m.name,
                    "Genre": m.genre,
                    "Rating": m.rating,
                    "Avg Rating": round(m.getAverageRating(), 1),
                    "Duration": m.duration,
                    "Release Date": m.release_date,
                    "Views": m.view_count
                })
            st.dataframe(pd.DataFrame(movie_data), use_container_width=True)

        # Add a new movie
        with tab_add:
            st.subheader("Add New Movie")
            new_name = st.text_input("Movie Title", key="add_name")
            new_genre = st.selectbox("Genre", ["Action", "Sci-Fi", "Drama", "Comedy", "Horror", "Romance", "Thriller"], key="add_genre")
            new_desc = st.text_area("Description", key="add_desc")
            new_rating = st.slider("Initial Rating", 1.0, 5.0, 3.0, 0.1, key="add_rat")
            new_duration = st.number_input("Duration (minutes)", 60, 300, 120, key="add_dur")
            new_date = st.date_input("Release Date", key="add_date")

            if st.button("➕ Add Movie", use_container_width=True):
                if not new_name:
                    st.error("Movie title is required.")
                else:
                    # Generate next movie ID
                    next_mid = len(system.movies) + 1
                    new_mid = f"M{next_mid:03d}"
                    new_movie = Movie(new_mid, new_name, new_genre, new_desc, new_rating, new_duration, new_date.strftime("%Y-%m-%d"))
                    system.movies.append(new_movie)
                    save_all_movies_to_csv(system.movies)
                    st.success(f"✓ Added **{new_name}** (ID: {new_mid})")
                    st.rerun()

        # Edit an existing movie
        with tab_edit:
            st.subheader("Edit Movie")
            if system.movies:
                edit_options = {f"{m.movie_id}: {m.name}": m for m in system.movies}
                edit_choice = st.selectbox("Select movie to edit", list(edit_options.keys()), key="edit_sel")
                edit_movie = edit_options[edit_choice]

                edit_name = st.text_input("Title", value=edit_movie.name, key="edit_name")
                edit_genre = st.text_input("Genre", value=edit_movie.genre, key="edit_genre")
                edit_desc = st.text_area("Description", value=edit_movie.description, key="edit_desc")
                edit_rating = st.slider("Base Rating", 1.0, 5.0, float(edit_movie.rating), 0.1, key="edit_rat")
                edit_duration = st.number_input("Duration", 60, 300, int(edit_movie.duration), key="edit_dur")

                if st.button("✏️ Save Changes", use_container_width=True):
                    edit_movie.name = edit_name
                    edit_movie.genre = edit_genre
                    edit_movie.description = edit_desc
                    edit_movie.rating = edit_rating
                    edit_movie.duration = edit_duration
                    save_all_movies_to_csv(system.movies)
                    st.success(f"✓ Updated **{edit_name}**")
                    st.rerun()

        # Remove a movie
        with tab_delete:
            st.subheader("Remove Movie")
            if system.movies:
                del_options = {f"{m.movie_id}: {m.name}": m for m in system.movies}
                del_choice = st.selectbox("Select movie to remove", list(del_options.keys()), key="del_sel")
                del_movie = del_options[del_choice]

                st.warning(f"You are about to remove **{del_movie.name}** ({del_movie.movie_id}).")
                if st.button("🗑️ Confirm Remove", use_container_width=True):
                    system.movies.remove(del_movie)
                    save_all_movies_to_csv(system.movies)
                    st.success(f"✓ Removed **{del_movie.name}**")
                    st.rerun()

# MAIN APP ROUTING
def main():
    st.set_page_config(
        page_title="AI Movie Recommendation System",
        page_icon="🎬",
        layout="wide"
    )

    # Check if user is logged in
    if not st.session_state.get("logged_in", False):
        page_login()
    elif st.session_state.get("role") == "admin":
        page_admin_console()
    else:
        page_user_dashboard()

if __name__ == "__main__":
    main()
