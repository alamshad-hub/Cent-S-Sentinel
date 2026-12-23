CEnT-S Sentinel

A Python project I built to keep track of changes in the CISIA CEnT-S examination calendar.

About the project

I started this project because I wanted a simpler way to keep track of the CISIA CEnT-S examination calendar.

I used to check the calendar manually to see if new exam dates were available or if the number of seats had changed. Doing that again and again was not very convenient, so I decided to try building a tool that could do the checking for me.

At first, I only had the idea of checking the calendar automatically. But as I continued working on it, I started adding more things. I wanted it to remember previous entries, recognise when something had changed, and notify people about those changes.

That is how the project gradually grew into what it is now.

What it does

- Checks the CISIA CEnT-S calendar for updates.
- Finds newly added examination dates.
- Detects changes in booking availability.
- Keeps track of increases in available seats.
- Saves calendar information in an SQLite database.
- Supports email and Telegram notifications.
- Includes subscriber registration and email verification.
- Handles subscriber consent and email unsubscribing.
- Has an admin interface for managing the application.
- Uses a queue to manage notifications and retry failed deliveries.
- Prevents repeated notifications for the same unchanged information.

Technologies I used

Technology| How I used it
Python| Building the main application
Flask| Creating the web application and admin interface
SQLite| Storing calendar entries and other data
HTML and CSS| Building the web pages
Telegram Bot API| Connecting the project with Telegram
SMTP| Handling email delivery
Python test scripts| Checking different parts of the application

How it works

The application gets information from the public CISIA calendar and compares it with the information it has already saved.

For example, if a new examination date appears or the number of available seats increases, the application can recognise that change instead of simply treating it as another calendar entry.

It then saves the change in the database and prepares a notification.

I kept the monitoring and notification parts separate, so checking the calendar and sending messages are handled by different components. This also makes it easier to manage failed deliveries and retry them when needed.

Project structure

I divided the project into different Python files rather than putting everything in one place. Each file handles a particular part of the application.

Cent-S-Sentinel/
│
├── main.py
├── monitor.py
├── calendar_fetcher.py
├── database.py
├── detector.py
├── scheduler.py
│
├── delivery_worker.py
├── delivery_status.py
├── notification_builder.py
│
├── email_sender.py
├── telegram_bot.py
├── telegram_sender.py
│
├── admin_routes.py
├── unsubscribe_routes.py
├── unsubscribe_tokens.py
├── setup_admin.py
│
├── templates/
├── test_*.py
├── requirements.txt
├── .env.example
└── README.md

Setting it up

If you want to run the project locally, you can start with these steps.

1. Clone the repository

git clone https://github.com/alamshad-hub/Cent-S-Sentinel.git
cd Cent-S-Sentinel

2. Install the required packages

pip install -r requirements.txt

3. Create the environment file

cp .env.example .env

Add the required settings to ".env" for your own environment. Keep your private credentials there and do not upload them to GitHub.

4. Start the application

python main.py

The scheduler and Telegram bot have their own components and need to be configured separately before use.

Testing

I also spent time testing different parts of the project because I wanted to make sure that the main features were working as expected.

The project includes tests for things like calendar updates, change detection, database operations, notification delivery, and security.

To run the test scripts:

for f in test_*.py; do
    echo "Running $f"
    python "$f" || break
done

To check the Python files for compilation errors:

python -m compileall -q .

A few things about security

Since the project deals with subscriber information, I did not want to leave security as an afterthought.

I added email verification, subscriber consent handling, secure unsubscribe links, CSRF protection, and protections against repeated admin login attempts.

Private settings and credentials are also kept outside the main source code in an environment file.

These features have been tested during development, although the application has not yet gone through a full production security review.

Current status

The project has been developed and tested locally, but it has not been publicly deployed yet.

Email and Telegram live delivery are disabled by default. Some additional configuration and deployment work is still needed before it can be used as a public service.

A little about why I made it

I wanted to build something that solved an actual problem instead of just making another small programming project.

While working on CEnT-S Sentinel, I got to deal with things I had not worked with together before, such as databases, automated monitoring, APIs, notification systems, and web application security.

It was not always straightforward, and some parts took more time than I expected. But figuring out how the different pieces work together was probably the most valuable part of building it.

This is an independent project and is not affiliated with or operated by CISIA.
