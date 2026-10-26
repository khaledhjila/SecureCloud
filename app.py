from flask import Flask, render_template_string

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SecureCloud</title>
    <style>
        * { box-sizing: border-box; }
        body {
            margin: 0;
            font-family: Arial, sans-serif;
            background: #0f172a;
            color: #f8fafc;
        }
        header {
            padding: 24px 8%;
            border-bottom: 1px solid #334155;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .logo { font-size: 25px; font-weight: bold; }
        .logo span { color: #38bdf8; }
        main { max-width: 1000px; margin: 70px auto; padding: 24px; }
        .badge {
            color: #7dd3fc;
            background: #082f49;
            display: inline-block;
            padding: 8px 12px;
            border-radius: 20px;
        }
        h1 { font-size: 42px; margin-bottom: 12px; }
        .intro { color: #cbd5e1; line-height: 1.7; }
        .cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 20px;
            margin-top: 35px;
        }
        .card {
            background: #1e293b;
            border: 1px solid #334155;
            padding: 24px;
            border-radius: 14px;
        }
        .icon { font-size: 30px; }
        .card p { color: #cbd5e1; line-height: 1.6; }
        .status { color: #4ade80; }
        footer { text-align: center; color: #94a3b8; padding: 30px; }
    </style>
</head>
<body>
    <header>
        <div class="logo">Secure<span>Cloud</span></div>
        <div>Cloud Security Project</div>
    </header>
    <main>
        <div class="badge">● Development environment</div>
        <h1>Welcome to SecureCloud</h1>
        <p class="intro">
            A cloud file management platform designed with security,
            reliability and open-source technologies in mind.
        </p>
        <div class="cards">
            <section class="card">
                <div class="icon">☁️</div>
                <h2>Cloud Storage</h2>
                <p>A foundation for managing and storing files securely.</p>
                <div class="status">Planned</div>
            </section>
            <section class="card">
                <div class="icon">🔐</div>
                <h2>Security</h2>
                <p>Authentication, access control and secure configuration.</p>
                <div class="status">In development</div>
            </section>
            <section class="card">
                <div class="icon">📊</div>
                <h2>Monitoring</h2>
                <p>A future dashboard for application health and metrics.</p>
                <div class="status">Planned</div>
            </section>
        </div>
    </main>
    <footer>SecureCloud · Open-source technologies · Student project</footer>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
