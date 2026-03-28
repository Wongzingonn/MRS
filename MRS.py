# AI-based Movie Recommendation System (MRS)
import csv
import os
from datetime import datetime

# Get the folder where this script is located (used to find CSV files)
DATA_DIR = os.path.dirname(os.path.abspath(__file__))

class Movie:
    # Represents a movie with its details and tracks all user ratings.
    def __init__(self, movie_id, name, genre, description, rating, duration, release_date):
        self.movie_id = movie_id
        self.name = name
        self.genre = genre                  
        self.description = description
        self.rating = float(rating)         
        self.duration = int(duration)
        self.release_date = release_date
        self.view_count = 0                 
        self.user_ratings = []             

    def getDetails(self):
        # Display movie information in a single line.
        print(f"  {self.movie_id} | {self.name} | {self.genre} | Rating: {self.getAverageRating():.1f}")

    def getViewCount(self):
        # Return total number of times this movie was watched.
        return self.view_count

    def updateRating(self, new_rating):
        # Add a new user rating to the movie's rating list.
        self.user_ratings.append(float(new_rating))

    def getAverageRating(self):
        # Calculate average rating from all user ratings.
        # If no user has rated it yet, return the base rating from CSV.
        if self.user_ratings:
            return sum(self.user_ratings) / len(self.user_ratings)
        return self.rating

class User:
    # Base class representing a user in the system.
    def __init__(self, user_id, name, birth_date, nation, payment_method,
                 subscription_id, subscription_date):
        self.user_id = user_id
        self.name = name
        self.birth_date = birth_date
        self.nation = nation
        self.payment_method = payment_method
        self.subscription_id = subscription_id
        self.subscription_date = subscription_date

    def viewDetails(self):
        # Print basic user profile information.
        print(f"  ID: {self.user_id} | Name: {self.name} | Nation: {self.nation}")

class BasicSubscriptionUser(User):
    # A user with a Basic subscription. Can watch, rate, and comment.
    def __init__(self, user_id, name, birth_date, nation, payment_method, subscription_id, subscription_date, plan, due_date):
        super().__init__(user_id, name, birth_date, nation, payment_method, subscription_id, subscription_date)
        self.subscription_plan = plan
        self.subscription_due_date = due_date
        self.viewing_history = []

    def watchMovie(self, movie, date, rating=None, comment=None):
        # Record that the user watched a movie.
        self.viewing_history.append({
            "movie": movie, "rating": float(rating) if rating else None,
            "date": date, "comment": comment
        })
        movie.view_count += 1               
        if rating:
            movie.updateRating(rating)       

    def rateMovie(self, movie, rating):
        # Update rating for a movie already in the user's history.
        for entry in self.viewing_history:
            if entry["movie"].movie_id == movie.movie_id:
                entry["rating"] = float(rating)
                movie.updateRating(rating)  
                return

    def viewHistory(self):
        # Display all movies this user has watched with ratings.
        print(f"\n  Viewing History for {self.name}:")
        if not self.viewing_history:
            print("    No history found.")
            return
        for entry in self.viewing_history:
            m = entry["movie"]
            r = entry["rating"] if entry["rating"] else "N/A"
            print(f"    - {m.name} ({m.genre}) | Rated: {r} | {entry['date']}")

class PremiumSubscriptionUser(User):
    # A Premium user. Has all Basic features plus device selection.
    def __init__(self, user_id, name, birth_date, nation, payment_method, subscription_id, subscription_date, plan, due_date):
        super().__init__(user_id, name, birth_date, nation, payment_method, subscription_id, subscription_date)
        self.subscription_plan = plan
        self.subscription_due_date = due_date
        self.viewing_history = []

    def watchMovie(self, movie, date, rating=None, comment=None):
        # Record a watch event, increment view count, store rating.
        self.viewing_history.append({
            "movie": movie, "rating": float(rating) if rating else None,
            "date": date, "comment": comment
        })
        movie.view_count += 1
        if rating:
            movie.updateRating(rating)

    def rateMovie(self, movie, rating):
        # Update rating for a previously watched movie.
        for entry in self.viewing_history:
            if entry["movie"].movie_id == movie.movie_id:
                entry["rating"] = float(rating)
                movie.updateRating(rating)
                return

    def selectDeviceToPlay(self, device):
        # Premium-only: choose a playback device.
        print(f"  Playing on: {device}")

    def viewHistory(self):
        # Display viewing history with [Premium] label.
        print(f"\n  Viewing History for {self.name} [Premium]:")
        if not self.viewing_history:
            print("    No history found.")
            return
        for entry in self.viewing_history:
            m = entry["movie"]
            r = entry["rating"] if entry["rating"] else "N/A"
            print(f"    - {m.name} ({m.genre}) | Rated: {r} | {entry['date']}")

class RecommendationEngine:

    def __init__(self):
        self.algorithm = "Content-Based Filtering + Highest Ratings"

    def analyzeUserPreference(self, user):
        # Count how many times the user watched each genre,
        # then return genres sorted by frequency (most watched first).
        genre_count = {}
        for entry in user.viewing_history:
            genre = entry["movie"].genre
            genre_count[genre] = genre_count.get(genre, 0) + 1
        sorted_genres = sorted(genre_count, key=genre_count.get, reverse=True)
        return sorted_genres

    def recommendMovieToUser(self, user, all_movies, top_n=5):
        # Generate personalised recommendations
        watched_ids = {e["movie"].movie_id for e in user.viewing_history}
        unwatched = [m for m in all_movies if m.movie_id not in watched_ids]

        preferred_genres = self.analyzeUserPreference(user)

        matched = [m for m in unwatched if m.genre in preferred_genres]
        others = [m for m in unwatched if m.genre not in preferred_genres]

        matched.sort(key=lambda m: m.getAverageRating(), reverse=True)
        others.sort(key=lambda m: m.getAverageRating(), reverse=True)

        recommendations = (matched + others)[:top_n]
        return recommendations

    def getMostPopularGenre(self, all_movies):
        # Find the most popular genre by counting total views per genre.
        genre_views = {}
        for movie in all_movies:
            genre_views[movie.genre] = genre_views.get(movie.genre, 0) + movie.view_count
        if genre_views:
            return max(genre_views, key=genre_views.get), genre_views
        return "N/A", {}

    def getTop3TrendingMovies(self, all_movies):
        # Get the top 3 trending movies based on view count then rating.
        sorted_movies = sorted(all_movies, key=lambda m: (m.view_count, m.getAverageRating()), reverse=True)
        return sorted_movies[:3]

    def getWatchCountPerUser(self, users):
        # Return a list of (user_name, watch_count) for all users.
        result = []
        for uid, user in users.items():
            result.append((user.name, len(user.viewing_history)))
        return result

class MRS:
    # Main system class.
    def __init__(self):
        self.name = "AI Movie Recommendation System"
        self.movies = []
        self.users = {}
        self.engine = RecommendationEngine()
        self.current_user = None  # Stores the logged-in user object

    def loadData(self):
        # Load all data from CSV files into objects.
        # Load movies from movies.csv
        with open(os.path.join(DATA_DIR, "movies.csv"), encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.movies.append(Movie(
                    row["ID"], row["Name"], row["Type"], row["Description"],
                    row["Rating"], row["Duration"], row["ReleaseDate"]
                ))

        # Load users from users.csv
        with open(os.path.join(DATA_DIR, "users.csv"), encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["SubscriptionType"] == "Premium":
                    user = PremiumSubscriptionUser(
                        row["ID"], row["Name"], row["BirthDate"], row["Nation"],
                        row["PaymentMethod"], row["SubscriptionID"],
                        row["SubscriptionDate"], row["SubscriptionPlan"],
                        row["SubscriptionDueDate"])
                else:
                    user = BasicSubscriptionUser(
                        row["ID"], row["Name"], row["BirthDate"], row["Nation"],
                        row["PaymentMethod"], row["SubscriptionID"],
                        row["SubscriptionDate"], row["SubscriptionPlan"],
                        row["SubscriptionDueDate"])
                self.users[user.user_id] = user

        # Load viewing history from viewing_history.csv
        movie_map = {m.movie_id: m for m in self.movies}
        with open(os.path.join(DATA_DIR, "viewing_history.csv"), encoding="utf-8") as f:
            for row in csv.DictReader(f):
                uid, mid = row["UserID"], row["MovieID"]
                if uid in self.users and mid in movie_map:
                    self.users[uid].watchMovie(
                        movie_map[mid], row["WatchDate"],
                        row["Rating"], row["Comment"])

        print(f"  Loaded {len(self.movies)} movies, {len(self.users)} users.")

    def _loginScreen(self):
        while True:
            print(f"\n{'='*50}")
            print(f"  {self.name}")
            print(f"{'='*50}")
            print("  1. Login")
            print("  2. Register")
            print("  3. Exit")
            print(f"{'='*50}")
            choice = input("  Choice: ").strip()

            if choice == "1":
                # Login: validate User ID and Name against loaded data
                uid = input("  Enter User ID: ").strip().upper()
                name = input("  Enter Name: ").strip()

                if uid in self.users and self.users[uid].name.lower() == name.lower():
                    self.current_user = self.users[uid]
                    print(f"\n  Welcome back, {self.current_user.name}!")
                    return True  # Login successful
                else:
                    print("  Invalid ID or Name. Please try again.")

            elif choice == "2":
                self._register()

            elif choice == "3":
                print("  Goodbye!")
                return False  # User chose to exit

            else:
                print("  Invalid choice.")

    def _register(self):
        print(f"\n{'─'*50}")
        print("  New User Registration")
        print(f"{'─'*50}")

        # Auto-generate next User ID (e.g. U006 if 5 users exist)
        next_num = len(self.users) + 1
        new_id = f"U{next_num:03d}"

        name = input("  Enter your name: ").strip()
        birth_date = input("  Enter birth date (YYYY-MM-DD): ").strip()
        nation = input("  Enter nation: ").strip()
        payment = input("  Payment method (Credit Card/PayPal/Debit Card): ").strip()

        # Choose subscription type
        print("  Subscription type:")
        print("    1. Basic")
        print("    2. Premium")
        sub_choice = input("  Choice (1/2): ").strip()
        sub_type = "Premium" if sub_choice == "2" else "Basic"

        # Choose subscription plan
        print("  Subscription plan:")
        print("    1. Monthly")
        print("    2. Annual")
        plan_choice = input("  Choice (1/2): ").strip()
        plan = "Annual" if plan_choice == "2" else "Monthly"

        # Generate subscription details
        today = datetime.now().strftime("%Y-%m-%d")
        sub_id = f"SUB{next_num:03d}"
        # Due date: +30 days for Monthly, +365 days for Annual
        if plan == "Monthly":
            from datetime import timedelta
            due_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        else:
            from datetime import timedelta
            due_date = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")

        # Create the appropriate user object
        if sub_type == "Premium":
            new_user = PremiumSubscriptionUser(
                new_id, name, birth_date, nation, payment,
                sub_id, today, plan, due_date)
        else:
            new_user = BasicSubscriptionUser(
                new_id, name, birth_date, nation, payment,
                sub_id, today, plan, due_date)

        # Add to the users dictionary
        self.users[new_id] = new_user

        # Save to users.csv so it persists
        path = os.path.join(DATA_DIR, "users.csv")
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([new_id, name, birth_date, nation, payment, sub_id, today, sub_type, plan, due_date])

        print(f"\n  Registration successful!")
        print(f"  Your User ID is: {new_id}")
        print(f"  Your Name is: {name}")
        print(f"  Please use these to login.")

    def getUserInterface(self):
        # Load data, then show login screen before the main menu.
        self.loadData()

        # Show login/register screen first
        if not self._loginScreen():
            return 

        # Main menu loop (user is now logged in)
        while True:
            print(f"\n{'='*50}")
            print(f"  Logged in as: {self.current_user.name} ({self.current_user.user_id})")
            print(f"{'='*50}")
            print("  1. View my viewing history")
            print("  2. Get my movie recommendations")
            print("  3. Show insights (genre, trending, watch counts)")
            print("  4. Watch a new movie & rate it")
            print("  5. Logout")
            print(f"{'='*50}")
            choice = input("  Choice: ").strip()

            if choice == "1":
                self._viewHistory()
            elif choice == "2":
                self._showRecommendations()
            elif choice == "3":
                self._showInsights()
            elif choice == "4":
                self._simulateNewEvent()
            elif choice == "5":
                print(f"  Logged out. Goodbye, {self.current_user.name}!")
                self.current_user = None
                if not self._loginScreen():
                    return
            else:
                print("  Invalid choice.")

    def _viewHistory(self):
        # Option 1: Show the logged-in user's viewing history.
        self.current_user.viewDetails()
        self.current_user.viewHistory()

    def _showRecommendations(self):
        # Option 2: Generate and display recommendations for logged-in user.
        user = self.current_user
        preferred = self.engine.analyzeUserPreference(user)
        recs = self.engine.recommendMovieToUser(user, self.movies)

        print(f"\n  Recommendations for {user.name}")
        print(f"  Preferred genres: {', '.join(preferred) if preferred else 'N/A (no history yet)'}")
        print(f"  {'─'*46}")
        if recs:
            for i, m in enumerate(recs, 1):
                print(f"  {i}. {m.name} ({m.genre}) - Rating: {m.getAverageRating():.1f}")
        else:
            print("  No recommendations available.")

    def _showInsights(self):
        # Option 3: Display insights - popular genre, trending, watch counts.
        print(f"\n{'='*50}")
        print("  INSIGHTS")
        print(f"{'='*50}")

        # i. Most popular genre
        top_genre, genre_views = self.engine.getMostPopularGenre(self.movies)
        print(f"\n  i. Most Popular Genre: {top_genre}")
        for genre, views in sorted(genre_views.items(), key=lambda x: x[1], reverse=True):
            print(f"     - {genre}: {views} total views")

        # ii. Top 3 trending movies
        trending = self.engine.getTop3TrendingMovies(self.movies)
        print(f"\n  ii. Top 3 Trending Movies:")
        for i, m in enumerate(trending, 1):
            print(f"     {i}. {m.name} ({m.genre}) | Views: {m.view_count} | Avg Rating: {m.getAverageRating():.1f}")

        # iii. Total watch count per user
        watch_counts = self.engine.getWatchCountPerUser(self.users)
        print(f"\n  iii. Total Watch Count Per User:")
        for name, count in watch_counts:
            print(f"     - {name}: {count} movies watched")

    def _saveToCSV(self, user_id, movie_id, rating, date, comment):
        # Append a new viewing record to viewing_history.csv so it persists.
        path = os.path.join(DATA_DIR, "viewing_history.csv")
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([user_id, movie_id, rating, date, comment])

    def _simulateNewEvent(self):
        # Option 4: Let the logged-in user watch a new movie and rate it.
        # Shows how recommendations change before and after the event.
        user = self.current_user
        uid = user.user_id

        # Show BEFORE recommendations
        print(f"\n  ── BEFORE new event ──")
        preferred_before = self.engine.analyzeUserPreference(user)
        recs_before = self.engine.recommendMovieToUser(user, self.movies)
        print(f"  Preferred genres: {', '.join(preferred_before) if preferred_before else 'N/A'}")
        print(f"  Current recommendations:")
        for i, m in enumerate(recs_before, 1):
            print(f"    {i}. {m.name} ({m.genre}) - Rating: {m.getAverageRating():.1f}")

        # Show available unwatched movies
        watched_ids = {e["movie"].movie_id for e in user.viewing_history}
        unwatched = [m for m in self.movies if m.movie_id not in watched_ids]

        if not unwatched:
            print("\n  You have watched all available movies!")
            return

        print(f"\n  Available movies to watch:")
        for m in unwatched:
            print(f"    {m.movie_id}: {m.name} ({m.genre})")

        # Get user input
        mid = input("  Enter Movie ID to watch (e.g. M006): ").strip().upper()
        movie_map = {m.movie_id: m for m in self.movies}
        if mid not in movie_map or mid in watched_ids:
            print("  Invalid or already watched movie.")
            return

        rating = input("  Enter rating (1.0 - 5.0): ").strip()
        try:
            rating = float(rating)
        except ValueError:
            print("  Invalid rating.")
            return

        # Record the new watch + rating event
        movie = movie_map[mid]
        today = datetime.now().strftime("%Y-%m-%d")
        comment = "New watch event"
        user.watchMovie(movie, today, rating, comment)

        # Save to CSV so data persists
        self._saveToCSV(uid, mid, rating, today, comment)
        print(f"\n  ✓ {user.name} watched '{movie.name}' and rated it {rating}")
        print(f"  ✓ Saved to viewing_history.csv")

        # Show AFTER recommendations
        print(f"\n  ── AFTER new event ──")
        preferred_after = self.engine.analyzeUserPreference(user)
        recs_after = self.engine.recommendMovieToUser(user, self.movies)
        print(f"  Preferred genres: {', '.join(preferred_after)}")
        print(f"  Updated recommendations:")
        for i, m in enumerate(recs_after, 1):
            print(f"    {i}. {m.name} ({m.genre}) - Rating: {m.getAverageRating():.1f}")

        # Highlight what changed
        before_names = [m.name for m in recs_before]
        after_names = [m.name for m in recs_after]
        if before_names != after_names:
            print(f"\n  → Recommendations have changed after the new event!")
        else:
            print(f"\n  → Recommendations stayed the same (genre/rating order unchanged).")

if __name__ == "__main__":
    system = MRS()
    system.getUserInterface()
