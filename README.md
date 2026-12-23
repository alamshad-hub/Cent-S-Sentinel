# CEnT-S Sentinel

Automated CISIA CEnT-S Examination Calendar Monitoring & Notification System

CEnT-S Sentinel is an independent Python-based project designed to monitor the CISIA CEnT-S examination calendar and identify important updates.

The system tracks calendar changes, stores event information, detects availability updates, and coordinates notifications through email and Telegram.

## Project Status

Developed and tested local prototype. Not publicly deployed.

## Key Features

- Automated monitoring of the CISIA CEnT-S examination calendar.
- Detection of new entries, availability changes, and seat increases.
- SQLite database for calendar entries, event history, subscribers, and notification records.
- Notification queue for managing email and Telegram deliveries.
- Telegram bot integration and subscriber management.
- Email verification and unsubscribe workflows.
- Admin authentication, CSRF protection, secure sessions, and login rate limiting.
- Automated tests for event detection, database operations, delivery workflows, and security.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Flask | Web application |
| SQLite | Database |
| HTML/CSS | Web interface |
| Telegram Bot API | Telegram integration |
| SMTP | Email notifications |
| Git | Version control |

## Project Structure

CEnT-S-Sentinel/
├── main.py
├── monitor.py
├── calendar_fetcher.py
├── database.py
├── detector.py
├── delivery_worker.py
├── scheduler.py
├── telegram_bot.py
├── telegram_sender.py
├── email_sender.py
├── templates/
├── test_*.py
├── requirements.txt
├── .env.example
└── README.md

## Installation

Clone the repository:

git clone https://github.com/YOUR_USERNAME/CEnT-S-Sentinel.git
cd CEnT-S-Sentinel

Install the dependencies:

pip install -r requirements.txt

Create your local environment file:

cp .env.example .env

Configure your environment variables before running the application.

## Running the Application

Start the Flask application:

python main.py

Start the Telegram bot:

python telegram_bot.py

Start the scheduler:

python scheduler.py

The scheduler is disabled by default. Configure it carefully before enabling automated monitoring or live notifications.

## Testing

Run the available test scripts:

for f in test_*.py; do
    echo "Running $f"
    python "$f" || break
done

Check Python compilation:

python -m compileall -q .

## Security and Privacy

- Keep API tokens, passwords, and secret keys private.
- Never upload your actual ".env" file.
- Do not publish subscriber databases or personal information.
- Obtain subscriber consent before sending notifications.
- Maintain email verification and unsubscribe functionality.
- Use HTTPS before enabling live email subscription workflows.

## Project Purpose

This project demonstrates practical implementation of backend development, database management, automation, event detection, notification systems, API integration, and application security.

---

Developed as an independent software engineering project.
