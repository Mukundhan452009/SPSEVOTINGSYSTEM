from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from datetime import date, timedelta
import pandas as pd
from pathlib import Path
import dframe as df
from functools import wraps

app = Flask(__name__)
app.secret_key = 'your_secret_key_here_change_in_production'

# Admin credentials
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin123'

# Decorators
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash("Admin login required", "danger")
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

def voter_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'voter_id' not in session:
            flash("Please login first", "danger")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --------------------------
# Routes
# --------------------------
@app.route('/')
def home():
    return render_template('home.html')

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        dob = request.form.get("dob")
        gender = request.form.get("gender")
        zone = request.form.get("zone")
        city = request.form.get("city")
        admission_no = request.form.get("admission_no")
        email = request.form.get("email")

        voter_id = df.taking_data_voter(name, gender, zone, city, dob, admission_no, email)
        if voter_id is None:
            flash("❌ Registration failed: This Admission Number or personal details are already registered. Please use a different Admission Number or verify your information.", "danger")
            return redirect(url_for("register"))

        flash(f"✅ Registration successful! Proceeding to voting page...", "success")
        # Set session and redirect directly to voting page
        session['voter_id'] = voter_id
        return redirect(url_for("vote"))

    max_date = date.today() - timedelta(days=365*18)
    min_date = date.today() - timedelta(days=365*100)
    return render_template("register.html", min_date=min_date, max_date=max_date)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        voter_id = request.form.get("voter_id")
        password = request.form.get("password")
        
        if not voter_id or not password:
            flash("Voter ID and Password required", "danger")
            return redirect(url_for("login"))
        
        try:
            voter_id = int(voter_id)
        except ValueError:
            flash("Invalid Voter ID", "danger")
            return redirect(url_for("login"))

        if df.verify(voter_id, password):
            if df.isEligible(voter_id):
                session['voter_id'] = voter_id
                return redirect(url_for("vote"))
            else:
                flash("You have already voted.", "danger")
                return redirect(url_for("login"))
        else:
            flash("Invalid Voter ID or Password", "danger")
            return redirect(url_for("login"))

    return render_template("login.html")

# --------------------------
# Forgot Password Routes (Add these)
# --------------------------
@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email")
        # For demo purposes, just show a message
        # In production, you would send an email
        flash("Password reset link would be sent to your email. For demo, use your Admission Number as password.", "info")
        return redirect(url_for("login"))
    
    return render_template("forgot_password.html")

@app.route("/reset_password/<token>", methods=["GET", "POST"])
def reset_password(token):
    if request.method == "POST":
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")
        
        if new_password != confirm_password:
            flash("Passwords do not match", "danger")
            return redirect(url_for("reset_password", token=token))
        
        if len(new_password) < 6:
            flash("Password must be at least 6 characters", "danger")
            return redirect(url_for("reset_password", token=token))
        
        flash("Password reset successful! Please login with your new password.", "success")
        return redirect(url_for("login"))
    
    return render_template("reset_password.html", token=token)

# --------------------------
# Admin Routes
# --------------------------
@app.route("/admin_login", methods=["GET","POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(url_for("admin_home"))
        else:
            flash("Invalid admin credentials", "danger")
            return redirect(url_for("admin_login"))
    return render_template("admin_login.html")

@app.route("/admin_home")
@admin_required
def admin_home():
    voters = df.get_all_voters()
    candidates = df.get_all_candidates()
    return render_template("admin_home.html", voters=voters, candidates=candidates)

@app.route("/admin/add_voter", methods=["GET", "POST"])
@admin_required
def admin_add_voter():
    if request.method == "POST":
        name = request.form.get("name")
        dob = request.form.get("dob")
        gender = request.form.get("gender")
        zone = request.form.get("zone")
        city = request.form.get("city")
        admission_no = request.form.get("admission_no")
        email = request.form.get("email")
        
        voter_id, message = df.admin_add_voter(name, gender, zone, city, dob, admission_no, email)
        if voter_id:
            flash(message, "success")
            return redirect(url_for("admin_home"))
        else:
            flash(message, "danger")
            return redirect(url_for("admin_add_voter"))
    
    max_date = date.today() - timedelta(days=365*18)
    min_date = date.today() - timedelta(days=365*100)
    return render_template("admin_add_voter.html", min_date=min_date, max_date=max_date)

@app.route("/admin/add_candidate", methods=["GET", "POST"])
@admin_required
def admin_add_candidate():
    if request.method == "POST":
        sign = request.form.get("sign")
        name = request.form.get("name")
        photo = request.form.get("photo")
        policy = request.form.get("policy")
        age = request.form.get("age")
        gender = request.form.get("gender")
        
        success, message = df.admin_add_candidate(sign, name, photo, policy, age, gender)
        if success:
            flash(message, "success")
            return redirect(url_for("admin_home"))
        else:
            flash(message, "danger")
            return redirect(url_for("admin_add_candidate"))
    
    return render_template("admin_add_candidate.html")

@app.route("/admin/show_votes")
@admin_required
def show_votes():
    votes = df.show_result()
    total_votes = sum(votes.values())
    winner = max(votes, key=votes.get) if votes else None
    return render_template("results.html", votes=votes, total_votes=total_votes, winner=winner)

@app.route("/admin/reset_all")
@admin_required
def reset_all():
    df.count_reset()
    flash("All data has been reset successfully", "success")
    return redirect(url_for("admin_home"))

@app.route("/vote", methods=["GET","POST"])
@voter_required
def vote():
    voter_id = session['voter_id']
    username = df.get_voter_name(voter_id)
    candidates = df.get_all_candidates()

    if request.method == "POST":
        vote_choices = request.form.getlist("candidates")
        
        if not vote_choices or len(vote_choices) != 2:
            flash("Please select exactly 2 candidates", "danger")
            return redirect(url_for("vote"))
        
        csv_success, csv_message = df.vote_update(vote_choices, voter_id)
        
        if csv_success:
            flash("Vote recorded successfully!", "success")
            session.pop('voter_id')
            return redirect(url_for("vote_success"))
        else:
            flash(csv_message, "danger")
            return redirect(url_for("vote"))

    return render_template("vote.html", candidates=candidates, username=username)

@app.route("/vote_success")
def vote_success():
    return render_template("vote_success.html")

@app.route("/results")
def results():
    votes = df.show_result()
    total_votes = sum(votes.values())
    winner = max(votes, key=votes.get) if votes else None
    return render_template("results.html", votes=votes, total_votes=total_votes, winner=winner)

# --------------------------
# API Endpoints
# --------------------------
@app.route("/api/stats")
def api_stats():
    try:
        df_voter = pd.read_csv(Path("database/voterList.csv"))
        total_voters = len(df_voter)
        votes_cast = df_voter['hasVoted'].sum() if 'hasVoted' in df_voter.columns else 0
        turnout = round((votes_cast / total_voters * 100), 1) if total_voters > 0 else 0
        
        return jsonify({
            'totalVoters': total_voters,
            'votesCast': int(votes_cast),
            'turnout': turnout
        })
    except Exception as e:
        return jsonify({'totalVoters': 0, 'votesCast': 0, 'turnout': 0})

@app.route("/api/candidates")
def api_candidates():
    try:
        df_cand = pd.read_csv(Path("database/cand_list.csv"))
        return jsonify({'count': len(df_cand)})
    except Exception as e:
        return jsonify({'count': 4})

# --------------------------
# Logout Routes
# --------------------------
@app.route("/logout")
def logout():
    session.pop('voter_id', None)
    flash("Logged out successfully", "success")
    return redirect(url_for("home"))

@app.route("/admin_logout")
def admin_logout():
    session.pop('admin_logged_in', None)
    flash("Admin logged out", "success")
    return redirect(url_for("home"))

if __name__ == "__main__":
    Path("database").mkdir(exist_ok=True)
    Path("static/videos").mkdir(exist_ok=True, parents=True)
    Path("static/images").mkdir(exist_ok=True, parents=True)
    app.run(debug=False, host='0.0.0.0', port=5000)