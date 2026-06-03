from flask import Flask, request, jsonify, redirect, render_template_string
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os, random, string, validators

app = Flask(__name__)

database_url = os.environ.get('DATABASE_URL', 'sqlite:///local.db')
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ---------- Model ----------
class ShortUrl(db.Model):
    id          = db.Column(db.Integer, primary_key=True)
    long_url    = db.Column(db.String(2048), nullable=False, unique=True)
    short_code  = db.Column(db.String(10), nullable=False, unique=True)
    visit_count = db.Column(db.Integer, default=0)
    last_accessed = db.Column(db.DateTime, nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

with app.app_context():
    db.create_all()

# ---------- Helper ----------
def generate_code():
    chars = string.ascii_letters + string.digits
    while True:
        code = ''.join(random.choices(chars, k=7))
        if not ShortUrl.query.filter_by(short_code=code).first():
            return code

# ---------- Routes ----------
HOME_HTML = '''
<!DOCTYPE html>
<html>
<head><title>ShortURL</title>
<style>
  body { font-family: Arial, sans-serif; max-width: 600px; margin: 60px auto; padding: 0 20px; }
  input[type=text] { width: 100%; padding: 10px; font-size: 16px; margin: 10px 0; box-sizing: border-box; }
  button { padding: 10px 20px; background: #6762a6; color: white; border: none; font-size: 16px; cursor: pointer; border-radius: 4px; }
  .result { margin-top: 20px; padding: 15px; background: #f0f0f0; border-radius: 4px; }
  .error  { margin-top: 20px; padding: 15px; background: #ffe0e0; border-radius: 4px; color: red; }
</style>
</head>
<body>
  # 🔗 ShortURL APP STAGING
  <form method="POST" action="/shorten">
    <input type="text" name="long_url" placeholder="Paste your long URL here..." required />
    <button type="submit">Shorten!</button>
  </form>
  {% if short_url %}
  <div class="result">
    ✅ Short URL: <a href="{{ short_url }}">{{ short_url }}</a>
    &nbsp;|&nbsp; <a href="{{ short_url }}/stats">View Stats</a>
  </div>
  {% endif %}
  {% if error %}
  <div class="error">❌ {{ error }}</div>
  {% endif %}
</body>
</html>
'''

@app.route('/')
def home():
    return render_template_string(HOME_HTML)

@app.route('/shorten', methods=['POST'])
def shorten():
    long_url = request.form.get('long_url', '').strip()

    # Validate URL
    if not validators.url(long_url):
        return render_template_string(HOME_HTML, error="Invalid URL! Please enter a valid URL including http:// or https://")

    # Check for duplicate
    existing = ShortUrl.query.filter_by(long_url=long_url).first()
    if existing:
        short_url = request.host_url + existing.short_code
        return render_template_string(HOME_HTML, short_url=short_url)

    # Create new short URL
    code = generate_code()
    new_url = ShortUrl(long_url=long_url, short_code=code)
    db.session.add(new_url)
    db.session.commit()

    short_url = request.host_url + code
    return render_template_string(HOME_HTML, short_url=short_url)

@app.route('/<code>')
def redirect_to_long(code):
    url = ShortUrl.query.filter_by(short_code=code).first_or_404()
    url.visit_count += 1
    url.last_accessed = datetime.utcnow()
    db.session.commit()
    return redirect(url.long_url)

@app.route('/<code>/stats')
def stats(code):
    url = ShortUrl.query.filter_by(short_code=code).first_or_404()
    return jsonify({
        'short_url'     : request.host_url + url.short_code,
        'long_url'      : url.long_url,
        'visit_count'   : url.visit_count,
        'last_accessed' : url.last_accessed.isoformat() if url.last_accessed else 'Never',
        'created_at'    : url.created_at.isoformat()
    })

if __name__ == '__main__':
    app.run(debug=True)
