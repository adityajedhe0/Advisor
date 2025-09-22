import os
import json
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'nextstep-advisor-2025-career-platform'
app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Allowed extensions for resume upload
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def init_database():
    """Initialize SQLite database with all required tables"""
    try:
        conn = sqlite3.connect('nextstep_advisor.db')
        cursor = conn.cursor()

        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                first_name TEXT DEFAULT '',
                last_name TEXT DEFAULT '',
                phone TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # User profiles table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                bio TEXT DEFAULT '',
                education_level TEXT DEFAULT '',
                experience_years INTEGER DEFAULT 0,
                current_role TEXT DEFAULT '',
                location TEXT DEFAULT '',
                skills TEXT DEFAULT '',
                interests TEXT DEFAULT '',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)

        # Career assessments table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                personality_scores TEXT,
                skills_scores TEXT,
                interests_scores TEXT,
                total_score INTEGER DEFAULT 0,
                assessment_data TEXT,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)

        # Resumes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS resumes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                filename TEXT NOT NULL,
                original_filename TEXT,
                file_path TEXT,
                file_size INTEGER DEFAULT 0,
                analysis_results TEXT,
                ats_score INTEGER DEFAULT 0,
                strengths TEXT,
                weaknesses TEXT,
                suggestions TEXT,
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)

        # Career recommendations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS career_recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                career_title TEXT,
                career_description TEXT,
                match_score REAL DEFAULT 0.0,
                match_reasons TEXT,
                salary_range TEXT DEFAULT '',
                growth_outlook TEXT DEFAULT '',
                required_skills TEXT,
                recommended_training TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)

        # Job market insights table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS job_market_insights (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                industry TEXT,
                job_title TEXT,
                demand_level TEXT,
                average_salary TEXT,
                growth_rate TEXT,
                key_skills TEXT,
                certifications TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
        conn.close()
        print("✅ Database initialized successfully!")
        return True
    except Exception as e:
        print(f"❌ Database initialization error: {e}")
        return False

def get_db_connection():
    """Get database connection with error handling"""
    try:
        conn = sqlite3.connect('nextstep_advisor.db')
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

# Career data for intelligent recommendations
CAREER_DATABASE = [
    {
        'title': 'Software Developer',
        'description': 'Design, develop, and maintain software applications using various programming languages and frameworks.',
        'required_skills': ['Programming', 'Problem-solving', 'Technical thinking', 'Debugging', 'Version Control'],
        'salary_range': '$65,000 - $130,000',
        'growth_outlook': 'Excellent (22% growth)',
        'keywords': ['technology', 'programming', 'software', 'development', 'coding', 'algorithms'],
        'training': ['Computer Science Degree', 'Coding Bootcamp', 'Online Programming Courses'],
        'certifications': ['AWS Certified Developer', 'Google Cloud Professional', 'Microsoft Azure Developer']
    },
    {
        'title': 'Data Scientist',
        'description': 'Analyze complex data to help organizations make data-driven decisions and predictions.',
        'required_skills': ['Statistics', 'Python/R', 'Machine Learning', 'Data Visualization', 'SQL'],
        'salary_range': '$75,000 - $150,000',
        'growth_outlook': 'Very High (35% growth)',
        'keywords': ['data', 'analytics', 'machine learning', 'statistics', 'AI', 'big data'],
        'training': ['Data Science Degree', 'Statistics Background', 'Machine Learning Courses'],
        'certifications': ['Google Data Analytics', 'IBM Data Science', 'Microsoft Azure Data Scientist']
    },
    {
        'title': 'Digital Marketing Specialist',
        'description': 'Develop and execute digital marketing strategies across various online channels.',
        'required_skills': ['Creativity', 'Analytics', 'Content Creation', 'Social Media', 'SEO/SEM'],
        'salary_range': '$45,000 - $85,000',
        'growth_outlook': 'Good (10% growth)',
        'keywords': ['marketing', 'social media', 'advertising', 'content', 'SEO', 'campaigns'],
        'training': ['Marketing Degree', 'Digital Marketing Courses', 'Content Creation Training'],
        'certifications': ['Google Ads', 'Facebook Blueprint', 'HubSpot Content Marketing']
    },
    {
        'title': 'Product Manager',
        'description': 'Lead product development from conception to launch, coordinating cross-functional teams.',
        'required_skills': ['Leadership', 'Strategic Thinking', 'Communication', 'Analytics', 'Project Management'],
        'salary_range': '$80,000 - $140,000',
        'growth_outlook': 'Very Good (19% growth)',
        'keywords': ['product', 'management', 'strategy', 'leadership', 'coordination', 'planning'],
        'training': ['Business Degree', 'Product Management Courses', 'MBA'],
        'certifications': ['Certified Scrum Product Owner', 'Product Management Certificate', 'Agile Certification']
    },
    {
        'title': 'UX/UI Designer',
        'description': 'Design user interfaces and experiences for digital products and applications.',
        'required_skills': ['Design Thinking', 'Prototyping', 'User Research', 'Visual Design', 'Wireframing'],
        'salary_range': '$55,000 - $105,000',
        'growth_outlook': 'Excellent (13% growth)',
        'keywords': ['design', 'user experience', 'interface', 'creativity', 'visual', 'usability'],
        'training': ['Design Degree', 'UX/UI Bootcamp', 'Design Thinking Courses'],
        'certifications': ['Adobe Certified Expert', 'Google UX Design', 'Nielsen Norman Group UX']
    },
    {
        'title': 'Cybersecurity Analyst',
        'description': 'Protect organizations from cyber threats and security breaches.',
        'required_skills': ['Security Protocols', 'Risk Assessment', 'Network Security', 'Incident Response', 'Ethical Hacking'],
        'salary_range': '$70,000 - $120,000',
        'growth_outlook': 'Very High (33% growth)',
        'keywords': ['security', 'cybersecurity', 'protection', 'hacking', 'networks', 'threats'],
        'training': ['Cybersecurity Degree', 'Security Bootcamp', 'Ethical Hacking Courses'],
        'certifications': ['CISSP', 'CEH', 'CompTIA Security+', 'CISM']
    },
    {
        'title': 'Business Analyst',
        'description': 'Analyze business processes and requirements to improve efficiency and drive growth.',
        'required_skills': ['Analysis', 'Business Intelligence', 'Communication', 'Documentation', 'Process Improvement'],
        'salary_range': '$60,000 - $110,000',
        'growth_outlook': 'Good (14% growth)',
        'keywords': ['business', 'analysis', 'requirements', 'processes', 'improvement', 'strategy'],
        'training': ['Business Degree', 'Business Analysis Courses', 'Six Sigma Training'],
        'certifications': ['CBAP', 'PMI-PBA', 'Six Sigma Green Belt', 'Tableau Certified']
    },
    {
        'title': 'Cloud Engineer',
        'description': 'Design, implement, and manage cloud computing systems and infrastructure.',
        'required_skills': ['Cloud Platforms', 'DevOps', 'Infrastructure', 'Automation', 'System Administration'],
        'salary_range': '$75,000 - $135,000',
        'growth_outlook': 'Very High (22% growth)',
        'keywords': ['cloud', 'AWS', 'Azure', 'infrastructure', 'devops', 'automation'],
        'training': ['Cloud Computing Courses', 'DevOps Training', 'System Administration'],
        'certifications': ['AWS Solutions Architect', 'Azure Fundamentals', 'Google Cloud Professional']
    }
]

@app.route('/')
def index():
    """Homepage with platform overview"""
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration with comprehensive validation"""
    if request.method == 'POST':
        try:
            # Get form data
            username = request.form.get('username', '').strip()
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')
            first_name = request.form.get('first_name', '').strip()
            last_name = request.form.get('last_name', '').strip()
            phone = request.form.get('phone', '').strip()

            # Validate required fields
            if not all([username, email, password]):
                flash('Please fill in all required fields.', 'error')
                return render_template('register.html')

            # Validate username
            if len(username) < 3:
                flash('Username must be at least 3 characters long.', 'error')
                return render_template('register.html')

            # Validate password
            if len(password) < 6:
                flash('Password must be at least 6 characters long.', 'error')
                return render_template('register.html')

            # Check if user exists
            conn = get_db_connection()
            if not conn:
                flash('Database connection error. Please try again.', 'error')
                return render_template('register.html')

            existing_user = conn.execute(
                'SELECT id FROM users WHERE username = ? OR email = ?', 
                (username, email)
            ).fetchone()

            if existing_user:
                flash('Username or email already exists. Please choose different credentials.', 'error')
                conn.close()
                return render_template('register.html')

            # Create new user
            password_hash = generate_password_hash(password)
            cursor = conn.execute(
                """INSERT INTO users (username, email, password_hash, first_name, last_name, phone)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (username, email, password_hash, first_name, last_name, phone)
            )

            user_id = cursor.lastrowid

            # Create default user profile
            conn.execute(
                """INSERT INTO user_profiles (user_id, bio, education_level, experience_years, current_role, location)
                   VALUES (?, '', '', 0, '', '')""",
                (user_id,)
            )

            conn.commit()
            conn.close()

            flash('Registration successful! Please log in to start your career journey.', 'success')
            return redirect(url_for('login'))

        except Exception as e:
            print(f"Registration error: {e}")
            flash('Registration failed. Please try again.', 'error')
            return render_template('register.html')

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User authentication with session management"""
    if request.method == 'POST':
        try:
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')

            if not username or not password:
                flash('Please enter both username and password.', 'error')
                return render_template('login.html')

            conn = get_db_connection()
            if not conn:
                flash('Database connection error. Please try again.', 'error')
                return render_template('login.html')

            # Check both username and email
            user = conn.execute(
                'SELECT * FROM users WHERE username = ? OR email = ?', 
                (username, username.lower())
            ).fetchone()
            conn.close()

            if user and check_password_hash(user['password_hash'], password):
                # Set session variables
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['first_name'] = user['first_name'] or user['username']
                session['email'] = user['email']

                flash(f'Welcome back, {session["first_name"]}!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid username/email or password. Please try again.', 'error')

        except Exception as e:
            print(f"Login error: {e}")
            flash('Login failed. Please try again.', 'error')

    return render_template('login.html')

@app.route('/logout')
def logout():
    """User logout with session cleanup"""
    user_name = session.get('first_name', 'User')
    session.clear()
    flash(f'Goodbye, {user_name}! You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

from datetime import datetime

def parse_date(value):
    """Convert SQLite timestamp strings to datetime objects safely"""
    try:
        return datetime.fromisoformat(value) if isinstance(value, str) else value
    except Exception:
        return None

@app.route('/dashboard')
def dashboard():
    """Main user dashboard with progress overview (safe version)"""
    if 'user_id' not in session:
        flash('Please log in to access your dashboard.', 'error')
        return redirect(url_for('login'))

    try:
        user_id = session['user_id']
        conn = get_db_connection()
        if not conn:
            flash('Database connection error.', 'error')
            return redirect(url_for('login'))

        # --- Get user information ---
        user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
        assessment = conn.execute(
            'SELECT * FROM assessments WHERE user_id = ? ORDER BY completed_at DESC LIMIT 1',
            (user_id,)
        ).fetchone()
        resume = conn.execute(
            'SELECT * FROM resumes WHERE user_id = ? ORDER BY upload_date DESC LIMIT 1',
            (user_id,)
        ).fetchone()
        rec_row = conn.execute(
            'SELECT COUNT(*) as count FROM career_recommendations WHERE user_id = ?',
            (user_id,)
        ).fetchone()
        profile = conn.execute(
            'SELECT * FROM user_profiles WHERE user_id = ?', (user_id,)
        ).fetchone()
        conn.close()

        # --- Safely handle missing data ---
        recommendations_count = rec_row['count'] if rec_row else 0

        # Convert to dicts and parse dates
        if user:
            user = dict(user)
            user['created_at'] = parse_date(user['created_at'])
        if assessment:
            assessment = dict(assessment)
            assessment['completed_at'] = parse_date(assessment['completed_at'])
        if resume:
            resume = dict(resume)
            resume['upload_date'] = parse_date(resume['upload_date'])
        if profile:
            profile = dict(profile)

        # --- Calculate progress ---
        progress = 0
        if profile and (profile.get('education_level') or profile.get('current_role')):
            progress += 25
        if assessment:
            progress += 35
        if resume:
            progress += 25
        if recommendations_count > 0:
            progress += 15

        return render_template(
            'dashboard.html',
            user=user,
            assessment=assessment,
            resume=resume,
            recommendations_count=recommendations_count,
            profile=profile,
            progress=progress
        )

    except Exception as e:
        print(f"Dashboard error: {e}")
        flash('Dashboard error. Please try again.', 'error')
        return redirect(url_for('login'))


@app.route('/assessment', methods=['GET', 'POST'])
def assessment():
    """Career assessment with intelligent analysis"""
    if 'user_id' not in session:
        flash('Please log in to take the career assessment.', 'error')
        return redirect(url_for('login'))

    if request.method == 'POST':
        try:
            user_id = session['user_id']

            # Collect assessment responses
            responses = {}
            for key in request.form.keys():
                if key.startswith(('personality_', 'skills_', 'interests_', 'goals_')):
                    responses[key] = int(request.form[key])

            # Calculate category scores
            personality_score = sum([responses.get(f'personality_{i}', 0) for i in range(1, 6)]) / 5
            skills_score = sum([responses.get(f'skills_{i}', 0) for i in range(1, 6)]) / 5
            interests_score = sum([responses.get(f'interests_{i}', 0) for i in range(1, 6)]) / 5
            goals_score = sum([responses.get(f'goals_{i}', 0) for i in range(1, 4)]) / 3

            total_score = (personality_score + skills_score + interests_score + goals_score) / 4

            # Save assessment to database
            conn = get_db_connection()
            if not conn:
                flash('Database connection error. Please try again.', 'error')
                return render_template('assessment.html')

            # Delete previous assessments and recommendations
            conn.execute('DELETE FROM assessments WHERE user_id = ?', (user_id,))
            conn.execute('DELETE FROM career_recommendations WHERE user_id = ?', (user_id,))

            # Insert new assessment
            conn.execute(
                """INSERT INTO assessments 
                   (user_id, personality_scores, skills_scores, interests_scores, 
                    total_score, assessment_data)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, json.dumps({'personality': personality_score}),
                 json.dumps({'skills': skills_score}),
                 json.dumps({'interests': interests_score}),
                 int(total_score * 20), json.dumps(responses))
            )

            # Generate career recommendations
            recommendations = generate_career_recommendations(responses, user_id)

            # Save recommendations
            for rec in recommendations:
                conn.execute(
                    """INSERT INTO career_recommendations 
                       (user_id, career_title, career_description, match_score, 
                        match_reasons, salary_range, growth_outlook, required_skills,
                        recommended_training)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (user_id, rec['title'], rec['description'], rec['match_score'], 
                     json.dumps(rec['reasons']), rec['salary_range'], 
                     rec['growth_outlook'], json.dumps(rec['required_skills']),
                     json.dumps(rec['training']))
                )

            conn.commit()
            conn.close()

            flash('Career assessment completed successfully! Check your personalized recommendations.', 'success')
            return redirect(url_for('recommendations'))

        except Exception as e:
            print(f"Assessment error: {e}")
            flash('Assessment submission failed. Please try again.', 'error')
            return render_template('assessment.html')

    return render_template('assessment.html')

from datetime import datetime
import traceback

def log_debug_upload(msg):
    """Write debug information to a log file for troubleshooting uploads"""
    try:
        with open('debug_upload.log', 'a', encoding='utf-8') as f:
            f.write(f"{datetime.now().isoformat()} - {msg}\n")
    except:
        print("Could not write to debug_upload.log")

@app.route('/resume', methods=['GET', 'POST'])
def resume_upload():
    """Resume upload and analysis system (with detailed debugging)"""
    if 'user_id' not in session:
        flash('Please log in to upload and analyze your resume.', 'error')
        return redirect(url_for('login'))

    if request.method == 'POST':
        try:
            # --- DEBUG INFO ---
            ct = request.content_type if request.content_type else 'Unknown'
            debug_info = {
                'content_type': ct,
                'content_length': request.content_length,
                'files_keys': list(request.files.keys()),
                'form_keys': list(request.form.keys()),
                'headers_content_type': request.headers.get('Content-Type')
            }
            print("DEBUG: resume_upload request:", debug_info)
            log_debug_upload(f"POST diagnostics: {debug_info}")

            # --- Check Content-Type ---
            if not ct.startswith('multipart/form-data'):
                msg = "Upload failed: request is not multipart/form-data. Check form enctype."
                print("DEBUG:", msg)
                log_debug_upload(msg)
                flash(msg, 'error')
                return redirect(request.url)

            # --- Retrieve File ---
            file = request.files.get('resume_file')
            if not file:
                # Try fallback: any file in request.files
                if request.files:
                    first_key = next(iter(request.files))
                    file = request.files[first_key]
                    log_debug_upload(f"Used fallback key: {first_key}")
                else:
                    msg = ("No file found in request. Ensure your form has "
                           "enctype='multipart/form-data' and correct file input name.")
                    log_debug_upload(msg)
                    flash(msg, 'error')
                    return redirect(request.url)

            filename = getattr(file, 'filename', '') or ''
            if filename.strip() == '':
                msg = "File object exists but filename is empty."
                print("DEBUG:", msg)
                log_debug_upload(msg)
                flash('No file selected. Please choose a valid file.', 'error')
                return redirect(request.url)

            secure_name = secure_filename(filename)
            if '.' in secure_name:
                ext = secure_name.rsplit('.', 1)[1].lower()
            else:
                ext = ''
            if ext not in ALLOWED_EXTENSIONS:
                flash('Invalid file type. Please upload PDF, DOC, DOCX, or TXT files only.', 'error')
                return redirect(request.url)

            # --- Save File ---
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
            unique_filename = timestamp + secure_name
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(file_path)
            file_size = os.path.getsize(file_path)
            log_debug_upload(f"Saved file: {file_path} ({file_size} bytes)")

            # --- Analyze Resume ---
            analysis_results = analyze_resume_comprehensive(file_path, secure_name, file_size)

            conn = get_db_connection()
            if not conn:
                flash('Database connection error. Please try again.', 'error')
                return redirect(request.url)

            user_id = session['user_id']
            conn.execute('DELETE FROM resumes WHERE user_id = ?', (user_id,))
            conn.execute(
                """INSERT INTO resumes 
                   (user_id, filename, original_filename, file_path, file_size,
                    analysis_results, ats_score, strengths, weaknesses, suggestions)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (user_id, unique_filename, secure_name, file_path, file_size,
                 json.dumps(analysis_results), analysis_results.get('ats_score', 0),
                 json.dumps(analysis_results.get('strengths', [])),
                 json.dumps(analysis_results.get('weaknesses', [])),
                 json.dumps(analysis_results.get('suggestions', [])))
            )
            conn.commit()
            conn.close()

            flash('Resume uploaded and analyzed successfully!', 'success')
            return redirect(url_for('resume_results'))

        except Exception as e:
            tb = traceback.format_exc()
            print("Resume upload exception:", e)
            print(tb)
            log_debug_upload(f"Exception during upload: {e}\n{tb}")
            flash('Resume upload failed. Please try again later.', 'error')
            return redirect(request.url)

    # --- GET REQUEST: Show Existing Resumes ---
    try:
        user_id = session['user_id']
        conn = get_db_connection()
        resumes = conn.execute(
            'SELECT * FROM resumes WHERE user_id = ? ORDER BY upload_date DESC',
            (user_id,)
        ).fetchall() if conn else []
        if conn:
            conn.close()
    except Exception as e:
        print(f"Resume retrieval error: {e}")
        log_debug_upload(f"Resume retrieval error: {e}")
        resumes = []

    return render_template('resume.html', resumes=resumes)

# --- DEBUG UPLOAD ROUTE (optional, for troubleshooting) ---
@app.route('/debug-upload', methods=['GET', 'POST'])
def debug_upload():
    """Temporary route to test file upload without login/session"""
    if request.method == 'POST':
        ct = request.content_type
        print("DEBUG-UPLOAD content_type:", ct)
        print("DEBUG-UPLOAD files keys:", list(request.files.keys()))
        for k, v in request.files.items():
            print(f" - key: {k}, filename: {v.filename}")
        if not request.files:
            flash('Debug: No files received. Check enctype & input name.', 'error')
            return redirect(request.url)
        file = next(iter(request.files.values()))
        filename = secure_filename(file.filename) or 'debug_upload'
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        path = os.path.join(app.config['UPLOAD_FOLDER'], f"debug_{datetime.now().strftime('%Y%m%d_%H%M%S_')}{filename}")
        file.save(path)
        flash(f"Debug: Saved {filename} to {path}", 'success')
        return redirect(request.url)

    return '''
    <h3>Debug Upload Test</h3>
    <form method="POST" enctype="multipart/form-data">
      <input type="file" name="resume_file" required>
      <button type="submit">Upload</button>
    </form>
    '''


@app.route('/resume-results')
def resume_results():
    """Display resume analysis results"""
    if 'user_id' not in session:
        flash('Please log in to view resume results.', 'error')
        return redirect(url_for('login'))

    try:
        user_id = session['user_id']
        conn = get_db_connection()
        if not conn:
            flash('Database connection error.', 'error')
            return redirect(url_for('resume_upload'))

        # Get latest resume analysis
        resume = conn.execute(
            'SELECT * FROM resumes WHERE user_id = ? ORDER BY upload_date DESC LIMIT 1', 
            (user_id,)
        ).fetchone()

        conn.close()

        if not resume:
            flash('No resume analysis found. Please upload a resume first.', 'error')
            return redirect(url_for('resume_upload'))

        # Parse JSON data
        try:
            analysis = json.loads(resume['analysis_results']) if resume['analysis_results'] else {}
            strengths = json.loads(resume['strengths']) if resume['strengths'] else []
            weaknesses = json.loads(resume['weaknesses']) if resume['weaknesses'] else []
            suggestions = json.loads(resume['suggestions']) if resume['suggestions'] else []
        except:
            analysis = {'error': 'Analysis data corrupted'}
            strengths = []
            weaknesses = []
            suggestions = []

        return render_template('resume_results.html', 
                             resume=resume, 
                             analysis=analysis,
                             strengths=strengths,
                             weaknesses=weaknesses,
                             suggestions=suggestions)

    except Exception as e:
        print(f"Resume results error: {e}")
        flash('Error retrieving resume results.', 'error')
        return redirect(url_for('resume_upload'))

@app.route('/recommendations')
def recommendations():
    """Display personalized career recommendations"""
    if 'user_id' not in session:
        flash('Please log in to view career recommendations.', 'error')
        return redirect(url_for('login'))

    try:
        user_id = session['user_id']
        conn = get_db_connection()
        if not conn:
            flash('Database connection error.', 'error')
            return redirect(url_for('dashboard'))

        # Get user's career recommendations
        recommendations_data = conn.execute(
            """SELECT * FROM career_recommendations 
               WHERE user_id = ? 
               ORDER BY match_score DESC, created_at DESC""", 
            (user_id,)
        ).fetchall()

        conn.close()

        # Parse JSON data
        parsed_recommendations = []
        for rec in recommendations_data:
            rec_dict = dict(rec)
            try:
                rec_dict['reasons'] = json.loads(rec['match_reasons']) if rec['match_reasons'] else []
                rec_dict['required_skills'] = json.loads(rec['required_skills']) if rec['required_skills'] else []
                rec_dict['training'] = json.loads(rec['recommended_training']) if rec['recommended_training'] else []
            except:
                rec_dict['reasons'] = []
                rec_dict['required_skills'] = []
                rec_dict['training'] = []
            parsed_recommendations.append(rec_dict)

        return render_template('recommendations.html', recommendations=parsed_recommendations)

    except Exception as e:
        print(f"Recommendations error: {e}")
        flash('Error retrieving recommendations.', 'error')
        return redirect(url_for('dashboard'))

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    """User profile management"""
    if 'user_id' not in session:
        flash('Please log in to access your profile.', 'error')
        return redirect(url_for('login'))

    user_id = session['user_id']

    if request.method == 'POST':
        try:
            # Update user profile
            bio = request.form.get('bio', '').strip()
            education_level = request.form.get('education_level', '').strip()
            experience_years = int(request.form.get('experience_years', 0))
            current_role = request.form.get('current_role', '').strip()
            location = request.form.get('location', '').strip()
            skills = request.form.get('skills', '').strip()
            interests = request.form.get('interests', '').strip()

            conn = get_db_connection()
            if not conn:
                flash('Database connection error.', 'error')
                return redirect(url_for('profile'))

            # Check if profile exists
            existing_profile = conn.execute(
                'SELECT id FROM user_profiles WHERE user_id = ?', (user_id,)
            ).fetchone()

            if existing_profile:
                # Update existing profile
                conn.execute(
                    """UPDATE user_profiles 
                       SET bio = ?, education_level = ?, experience_years = ?, 
                           current_role = ?, location = ?, skills = ?, interests = ?,
                           updated_at = CURRENT_TIMESTAMP
                       WHERE user_id = ?""",
                    (bio, education_level, experience_years, current_role, 
                     location, skills, interests, user_id)
                )
            else:
                # Create new profile
                conn.execute(
                    """INSERT INTO user_profiles 
                       (user_id, bio, education_level, experience_years, current_role, 
                        location, skills, interests)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (user_id, bio, education_level, experience_years, current_role, 
                     location, skills, interests)
                )

            conn.commit()
            conn.close()
            flash('Profile updated successfully!', 'success')

        except Exception as e:
            print(f"Profile update error: {e}")
            flash('Profile update failed. Please try again.', 'error')

    # Get user and profile data
    try:
        conn = get_db_connection()
        if not conn:
            flash('Database connection error.', 'error')
            return redirect(url_for('dashboard'))

        user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
        profile_data = conn.execute(
            'SELECT * FROM user_profiles WHERE user_id = ?', (user_id,)
        ).fetchone()

        # Get user statistics
        assessment_count = conn.execute(
            'SELECT COUNT(*) as count FROM assessments WHERE user_id = ?', (user_id,)
        ).fetchone()['count']

        resume_count = conn.execute(
            'SELECT COUNT(*) as count FROM resumes WHERE user_id = ?', (user_id,)
        ).fetchone()['count']

        recommendations_count = conn.execute(
            'SELECT COUNT(*) as count FROM career_recommendations WHERE user_id = ?', (user_id,)
        ).fetchone()['count']

        conn.close()

        if not user:
            flash('User not found.', 'error')
            session.clear()
            return redirect(url_for('login'))

        stats = {
            'assessments': assessment_count,
            'resumes': resume_count,
            'recommendations': recommendations_count
        }

        return render_template('profile.html', user=user, profile=profile_data, stats=stats)

    except Exception as e:
        print(f"Profile retrieval error: {e}")
        flash('Error loading profile.', 'error')
        return redirect(url_for('dashboard'))

def generate_career_recommendations(responses, user_id):
    """Generate intelligent career recommendations based on assessment"""
    recommendations = []

    try:
        for career in CAREER_DATABASE:
            match_score = calculate_advanced_match_score(career, responses)

            if match_score > 0.3:  # Only show good matches
                reasons = generate_detailed_match_reasons(career, responses)

                recommendations.append({
                    'title': career['title'],
                    'description': career['description'],
                    'match_score': round(match_score * 100, 1),
                    'reasons': reasons,
                    'salary_range': career['salary_range'],
                    'growth_outlook': career['growth_outlook'],
                    'required_skills': career['required_skills'],
                    'training': career.get('training', []),
                    'certifications': career.get('certifications', [])
                })

        # Sort by match score
        recommendations.sort(key=lambda x: x['match_score'], reverse=True)

        # Return top 6 recommendations
        return recommendations[:6] if recommendations else get_default_recommendations()

    except Exception as e:
        print(f"Recommendation generation error: {e}")
        return get_default_recommendations()

def calculate_advanced_match_score(career, responses):
    """Calculate sophisticated match score based on multiple factors"""
    try:
        score = 0.0

        # Personality matching (25% weight)
        personality_match = 0
        if responses.get('personality_1', 0) > 3:  # Team collaboration
            if 'Communication' in ' '.join(career['required_skills']) or 'Leadership' in ' '.join(career['required_skills']):
                personality_match += 0.2

        if responses.get('personality_2', 0) > 3:  # Problem solving
            if career['title'] in ['Software Developer', 'Data Scientist', 'Business Analyst']:
                personality_match += 0.3

        if responses.get('personality_3', 0) > 3:  # Creativity
            if career['title'] in ['UX/UI Designer', 'Digital Marketing Specialist']:
                personality_match += 0.3

        if responses.get('personality_4', 0) > 3:  # Leadership
            if 'Manager' in career['title'] or 'Leadership' in ' '.join(career['required_skills']):
                personality_match += 0.2

        score += personality_match * 0.25

        # Skills matching (35% weight)
        skills_match = 0
        if responses.get('skills_1', 0) > 3:  # Technical skills
            if career['title'] in ['Software Developer', 'Data Scientist', 'Cloud Engineer', 'Cybersecurity Analyst']:
                skills_match += 0.4

        if responses.get('skills_2', 0) > 3:  # Communication
            if 'Communication' in ' '.join(career['required_skills']):
                skills_match += 0.2

        if responses.get('skills_3', 0) > 3:  # Analytical
            if career['title'] in ['Data Scientist', 'Business Analyst', 'Cybersecurity Analyst']:
                skills_match += 0.2

        if responses.get('skills_4', 0) > 3:  # Creative
            if career['title'] in ['UX/UI Designer', 'Digital Marketing Specialist']:
                skills_match += 0.2

        score += skills_match * 0.35

        # Interests matching (25% weight)
        interests_match = 0
        if responses.get('interests_1', 0) > 3:  # Technology
            if 'technology' in ' '.join(career['keywords']).lower():
                interests_match += 0.3

        if responses.get('interests_2', 0) > 3:  # Data/Analytics
            if 'data' in ' '.join(career['keywords']).lower():
                interests_match += 0.3

        if responses.get('interests_3', 0) > 3:  # Creative work
            if 'design' in ' '.join(career['keywords']).lower():
                interests_match += 0.2

        if responses.get('interests_4', 0) > 3:  # Business
            if 'business' in ' '.join(career['keywords']).lower():
                interests_match += 0.2

        score += interests_match * 0.25

        # Goals matching (15% weight)
        goals_match = 0
        if responses.get('goals_1', 0) > 3:  # High salary
            avg_salary = extract_average_salary(career['salary_range'])
            if avg_salary > 80000:
                goals_match += 0.3

        if responses.get('goals_2', 0) > 3:  # Job security
            if 'Very High' in career['growth_outlook'] or 'Excellent' in career['growth_outlook']:
                goals_match += 0.4

        if responses.get('goals_3', 0) > 3:  # Work-life balance
            if career['title'] in ['UX/UI Designer', 'Digital Marketing Specialist']:
                goals_match += 0.3

        score += goals_match * 0.15

        return min(score, 1.0)  # Cap at 1.0

    except Exception as e:
        print(f"Match score calculation error: {e}")
        return 0.5

def extract_average_salary(salary_range):
    """Extract average salary from salary range string"""
    try:
        import re
        numbers = re.findall(r'[\d,]+', salary_range)
        if len(numbers) >= 2:
            low = int(numbers[0].replace(',', ''))
            high = int(numbers[1].replace(',', ''))
            return (low + high) / 2
        return 70000  # Default average
    except:
        return 70000

def generate_detailed_match_reasons(career, responses):
    """Generate detailed reasons for career match"""
    reasons = []

    try:
        # Personality-based reasons
        if responses.get('personality_1', 0) > 3 and 'Communication' in ' '.join(career['required_skills']):
            reasons.append("Your strong teamwork and communication skills align perfectly with this role")

        if responses.get('personality_2', 0) > 3 and career['title'] in ['Software Developer', 'Data Scientist']:
            reasons.append("Your problem-solving abilities are essential for this career path")

        if responses.get('personality_3', 0) > 3 and career['title'] in ['UX/UI Designer', 'Digital Marketing Specialist']:
            reasons.append("Your creative mindset is highly valued in this field")

        # Skills-based reasons
        if responses.get('skills_1', 0) > 3 and 'technical' in ' '.join(career['keywords']).lower():
            reasons.append("Your technical skills provide a strong foundation for this career")

        if responses.get('skills_3', 0) > 3 and 'data' in ' '.join(career['keywords']).lower():
            reasons.append("Your analytical abilities are crucial for success in this role")

        # Interest-based reasons
        if responses.get('interests_1', 0) > 3 and 'technology' in ' '.join(career['keywords']).lower():
            reasons.append("Your interest in technology matches the core focus of this career")

        # Growth and market reasons
        if 'Very High' in career['growth_outlook']:
            reasons.append("This field offers excellent job growth opportunities")

        if extract_average_salary(career['salary_range']) > 80000:
            reasons.append("This career offers competitive compensation and earning potential")

        # Ensure at least one reason
        if not reasons:
            reasons.append("This career aligns well with your overall assessment profile")

        return reasons[:4]  # Limit to 4 reasons

    except Exception as e:
        print(f"Reason generation error: {e}")
        return ["Good career match based on your assessment results"]

def get_default_recommendations():
    """Provide default recommendations when analysis fails"""
    return [
        {
            'title': 'Business Analyst',
            'description': 'Analyze business processes and requirements to improve efficiency.',
            'match_score': 75.0,
            'reasons': ['Versatile career with broad skill requirements'],
            'salary_range': '$60,000 - $110,000',
            'growth_outlook': 'Good (14% growth)',
            'required_skills': ['Analysis', 'Communication', 'Problem-solving'],
            'training': ['Business Analysis Courses', 'Six Sigma Training'],
            'certifications': ['CBAP', 'Six Sigma Green Belt']
        }
    ]

def analyze_resume_comprehensive(file_path, filename, file_size):
    """Comprehensive resume analysis with ATS scoring"""
    try:
        analysis = {
            'filename': filename,
            'file_size': file_size,
            'file_type': filename.split('.')[-1].upper() if '.' in filename else 'Unknown'
        }

        # Calculate ATS score based on multiple factors
        ats_score = calculate_ats_score(filename, file_path, file_size)
        analysis['ats_score'] = ats_score

        # Generate strengths based on file analysis
        strengths = []
        if filename.split('.')[-1].lower() == 'pdf':
            strengths.append("PDF format is ATS-friendly and maintains formatting")
            ats_score += 5

        if file_size < 2 * 1024 * 1024:  # Less than 2MB
            strengths.append("File size is appropriate for email and online applications")
            ats_score += 3

        if any(keyword in filename.lower() for keyword in ['resume', 'cv']):
            strengths.append("Professional filename clearly indicates document type")
            ats_score += 2

        # Generate weaknesses and suggestions
        weaknesses = []
        suggestions = []

        if file_size > 5 * 1024 * 1024:  # More than 5MB
            weaknesses.append("Large file size may cause upload issues")
            suggestions.append("Consider compressing the file to under 2MB")

        if filename.split('.')[-1].lower() not in ['pdf', 'doc', 'docx']:
            weaknesses.append("File format may not be compatible with all ATS systems")
            suggestions.append("Convert to PDF or Word format for better compatibility")

        # Add general suggestions
        suggestions.extend([
            "Include relevant keywords from job descriptions you're targeting",
            "Quantify achievements with specific numbers and percentages",
            "Use consistent formatting with clear section headers",
            "Ensure contact information is easily visible at the top",
            "Proofread carefully for spelling and grammar errors",
            "Tailor your resume for each job application",
            "Include a professional summary or objective statement",
            "Use action verbs to describe your accomplishments"
        ])

        # Ensure ATS score is within bounds
        analysis['ats_score'] = max(20, min(100, ats_score))
        analysis['strengths'] = strengths
        analysis['weaknesses'] = weaknesses
        analysis['suggestions'] = suggestions

        return analysis

    except Exception as e:
        print(f"Resume analysis error: {e}")
        return {
            'filename': filename,
            'error': f'Analysis failed: {str(e)}',
            'ats_score': 50,
            'strengths': [],
            'weaknesses': ['Could not analyze file content'],
            'suggestions': ['Please ensure the file is not corrupted and try again']
        }

def calculate_ats_score(filename, file_path, file_size):
    """Calculate comprehensive ATS compatibility score"""
    try:
        score = 45  # Base score

        # File format scoring
        file_ext = filename.split('.')[-1].lower() if '.' in filename else ''
        if file_ext == 'pdf':
            score += 20
        elif file_ext in ['doc', 'docx']:
            score += 18
        elif file_ext == 'txt':
            score += 10
        else:
            score += 5

        # Filename scoring
        filename_lower = filename.lower()
        if any(keyword in filename_lower for keyword in ['resume', 'cv', 'curriculum']):
            score += 8

        if not any(char in filename for char in ['@', '#', '$', '%', '&', '*', '(', ')']):
            score += 5

        # File size scoring
        if 100 * 1024 <= file_size <= 2 * 1024 * 1024:  # 100KB to 2MB
            score += 10
        elif file_size > 5 * 1024 * 1024:  # Over 5MB
            score -= 10
        elif file_size < 50 * 1024:  # Under 50KB
            score -= 5

        # File exists and is readable
        if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
            score += 7

        return max(20, min(100, score))

    except Exception as e:
        print(f"ATS score calculation error: {e}")
        return 50

# File serving route for uploaded files
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files securely"""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    try:
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    except Exception as e:
        print(f"File serving error: {e}")
        flash('File not found.', 'error')
        return redirect(url_for('resume_upload'))

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

@app.errorhandler(413)
def too_large(error):
    flash('File too large. Maximum size is 16MB.', 'error')
    return redirect(url_for('resume_upload'))

if __name__ == '__main__':
    print("🚀 Starting NextStep Advisor Platform...")
    print("=" * 60)

    # Initialize database
    if init_database():
        print("✅ Database initialized successfully!")
    else:
        print("❌ Database initialization failed!")
        exit(1)

    # Check upload directory
    try:
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        print(f"✅ Upload directory ready: {app.config['UPLOAD_FOLDER']}")
    except Exception as e:
        print(f"❌ Upload directory error: {e}")

    print("🌐 Server starting on http://localhost:5000")
    print("📊 Open your browser and navigate to the URL above")
    print("🎯 Your NextStep Advisor Platform is ready!")
    print("=" * 60)

    try:
        app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)
    except Exception as e:
        print(f"❌ Server startup error: {e}")
        print("💡 Try changing the port if it's already in use:")
        print("   Modify the last line: app.run(debug=True, port=5001)")
