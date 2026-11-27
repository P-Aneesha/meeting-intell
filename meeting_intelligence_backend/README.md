# AI Meeting Intelligence Platform — Backend

A Django REST Framework backend for an AI-powered meeting intelligence platform. It processes uploaded audio and video recordings, generates timestamped transcripts, identifies anonymous speakers, and extracts useful meeting insights using **Groq Whisper**, **Groq LLM**, and **MongoDB Atlas**.

The backend provides APIs for authentication, meeting management, transcription, speaker management, meeting analysis, action items, subscriptions, exports, and administrative operations.

---

## 1. Key Features

### Meeting Management

- Upload audio and video recordings.
- Store recordings using Cloudinary.
- Extract audio from video using FFmpeg.
- Track meeting processing status and progress.
- View, update, and delete meetings.
- Retry failed meeting processing.
- Enforce subscription-based upload limits.

### AI Transcription and Speaker Detection

- Convert audio into text using Groq Whisper.
- Generate timestamped transcript segments.
- Detect conversational turns using Groq LLM.
- Assign anonymous speaker labels such as `SPEAKER_1` and `SPEAKER_2`.
- Support speaker renaming and speaker assignment management.

### Meeting Intelligence

- Executive summaries.
- Key discussion points and topics.
- Decisions and final decisions.
- Action items with assignees and deadlines.
- Important questions and answers.
- Unresolved issues.
- Potential risks and blockers.

### Action Item Management

- View action items across meetings.
- Filter by meeting, assignee, and status.
- Search action items.
- Update task details and status.
- Track Pending, In Progress, and Completed tasks.

### Additional Features

- JWT-based authentication.
- Role-based access for members, managers, and administrators.
- Interactive Ask Meeting AI functionality.
- Transcript search.
- PDF, DOCX, TXT, SRT, and JSON exports.
- Subscription plans and Razorpay payment integration.
- Usage tracking and admin analytics.

---

## 2. Technology Stack

| Component            | Technology            |
| -------------------- | --------------------- |
| Backend Framework    | Django                |
| API Framework        | Django REST Framework |
| Database             | MongoDB Atlas         |
| Authentication       | JWT                   |
| Speech-to-Text       | Groq Whisper          |
| AI Analysis          | Groq LLM              |
| Media Processing     | FFmpeg                |
| File Storage         | Cloudinary            |
| Payments             | Razorpay              |
| Programming Language | Python                |
| Frontend Integration | React                 |

---

## 3. Project Architecture

```text
meeting_intelligence_backend/
│
├── manage.py
├── requirements.txt
├── .env.example
├── .env
├── README.md
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   ├── asgi.py
│   └── celery.py
│
├── apps/
│   ├── authentication/
│   ├── meetings/
│   ├── transcripts/
│   ├── speakers/
│   ├── analysis/
│   ├── actions/
│   ├── admin_dashboard/
│   ├── exports/
│   ├── subscriptions/
│   ├── calendar_events/
│   └── user_settings/
│
├── services/
│   ├── storage/
│   │   └── mongo.py
│   │
│   ├── whisper/
│   │   └── whisper_service.py
│   │
│   ├── groq/
│   │   ├── conversation_service.py
│   │   ├── analysis_service.py
│   │   └── usage_service.py
│   │
│   ├── media/
│   │   └── ffmpeg_service.py
│   │
│   └── pipeline/
│       └── processor.py
│
└── tasks/
```

_Note: This structure describes the main application modules. Individual files may vary depending on the current implementation._

---

## 4. Prerequisites

Install the following before setting up the project:

- Python 3.11
- pip
- MongoDB Atlas account
- Groq API key
- Cloudinary account
- FFmpeg installed and added to the system PATH
- Git

---

## 5. Installation and Setup

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd meeting_intelligence_backend
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

For macOS/Linux:

```bash
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the backend root directory.

Example configuration:

```ini
SECRET_KEY=your_django_secret_key
DEBUG=True

GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
WHISPER_MODEL=whisper-large-v3

MONGO_URI=your_mongodb_atlas_connection_string
MONGO_DB_NAME=meeting_intelligence

CLOUDINARY_CLOUD_NAME=your_cloudinary_cloud_name
CLOUDINARY_API_KEY=your_cloudinary_api_key
CLOUDINARY_API_SECRET=your_cloudinary_api_secret

RAZORPAY_KEY_ID=your_razorpay_key_id
RAZORPAY_KEY_SECRET=your_razorpay_key_secret
RAZORPAY_WEBHOOK_SECRET=your_razorpay_webhook_secret

FRONTEND_URL=http://localhost:5173
```

Use the exact environment variable names expected by your `settings.py`. If your project uses additional variables, add them to the `.env` file.

**Important:**

- Never commit `.env` to GitHub.
- Do not share API keys or database credentials publicly.
- Keep `.env.example` populated with placeholder values only.

### Create an Administrator

```powershell
python create_admin.py
```

The script prompts for the administrator name, email, and password. Admins
sign in with their account email and password.

### Step 5: Configure MongoDB Atlas

1. Create a MongoDB Atlas account.
2. Create a cluster.
3. Create a database user.
4. Configure Network Access for your development environment.
5. Copy the MongoDB connection string.
6. Add it to `MONGO_URI` in your `.env` file.
7. Set `MONGO_DB_NAME` to your database name.

The application uses MongoDB Atlas as its persistent database. Configure a working Atlas connection before starting the backend.

### Step 6: Configure FFmpeg

FFmpeg is required to extract audio from supported video recordings.

On Windows:

1. Download FFmpeg from https://www.gyan.dev/ffmpeg/builds/.
2. Extract the downloaded archive.
3. Add the `bin` directory to your system PATH.
4. Open a new terminal and verify:

```powershell
ffmpeg -version
```

### Step 7: Run Database Migrations

```bash
python manage.py migrate
```

### Step 8: Start the Development Server

```bash
python manage.py runserver 8000
```

The backend will be available at:

```text
http://127.0.0.1:8000/
```

---

## 6. Meeting Processing Workflow

The backend processes uploaded recordings through the following pipeline:

```text
Audio / Video Upload
        |
        v
File Validation
        |
        v
Cloudinary Upload
        |
        v
Audio Extraction (FFmpeg)
        |
        v
Speech-to-Text (Groq Whisper)
        |
        v
Timestamped Transcript Segments
        |
        v
Conversation Turn Detection
        |
        v
Anonymous Speaker Assignment
        |
        v
Meeting Intelligence Analysis
        |
        v
Action Item Generation
        |
        v
Save Results in MongoDB Atlas
        |
        v
Meeting Processing Completed
```

The processing pipeline also tracks stages, progress, completion status, and failure information.

---

## 7. API Reference

All protected endpoints require a valid JWT access token unless otherwise specified.

Include the following header in authenticated requests:

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

### Authentication

| Method | Endpoint              | Description          |
| ------ | --------------------- | -------------------- |
| POST   | `/api/auth/login/`    | User login           |
| POST   | `/api/auth/register/` | User registration    |
| POST   | `/api/auth/refresh/`  | Refresh access token |
| GET    | `/api/auth/profile/`  | Get user profile     |

The exact authentication routes depend on the URL configuration in the project.

### Meetings

| Method | Endpoint                     | Description            |
| ------ | ---------------------------- | ---------------------- |
| GET    | `/api/meetings/`             | List meetings          |
| POST   | `/api/meetings/`             | Upload a recording     |
| GET    | `/api/meetings/:id/`         | Get meeting details    |
| PATCH  | `/api/meetings/:id/`         | Update meeting details |
| DELETE | `/api/meetings/:id/`         | Delete a meeting       |
| POST   | `/api/meetings/:id/process/` | Retry processing       |
| GET    | `/api/meetings/:id/status/`  | Get processing status  |

### Transcripts

| Method | Endpoint                                         | Description                                       |
| ------ | ------------------------------------------------ | ------------------------------------------------- |
| GET    | `/api/meetings/:id/`                             | Retrieve transcript segments with meeting details |
| GET    | `/api/meetings/:id/transcript/search/?q=keyword` | Search transcript text                            |

### Speakers

Speaker functionality includes:

- Retrieving detected speakers.
- Renaming speakers.
- Updating speaker assignments.
- Propagating speaker-name changes to associated transcript segments.

Use the speaker routes configured in `apps/speakers/urls.py`.

### Meeting Intelligence

Meeting analysis includes:

- Summary.
- Key points.
- Topics.
- Decisions.
- Final decision.
- Action items.
- Deadlines.
- Questions.
- Unresolved issues.
- Risks and blockers.

### Ask Meeting AI

The Ask Meeting AI feature allows users to ask questions about a specific meeting and receive answers based on its transcript.

Example request:

```json
{
  "question": "What tasks were assigned during the meeting?"
}
```

The response structure depends on the implementation of the Ask Meeting AI endpoint.

### Action Items

| Method | Endpoint            | Description           |
| ------ | ------------------- | --------------------- |
| GET    | `/api/actions/`     | Retrieve action items |
| POST   | `/api/actions/`     | Create an action item |
| PATCH  | `/api/actions/:id/` | Update an action item |
| DELETE | `/api/actions/:id/` | Delete an action item |

Supported filters include:

```text
?status=pending
?status=in_progress
?status=completed
?meetingId=MEETING_ID
?assignee=NAME
?search=KEYWORD
```

### Meeting Exports

The export module supports:

| Format | Description                        |
| ------ | ---------------------------------- |
| PDF    | Meeting report                     |
| DOCX   | Word document                      |
| TXT    | Plain text transcript and analysis |
| SRT    | Timestamped subtitle file          |
| JSON   | Structured meeting data            |

Use the export routes configured in `apps/exports/urls.py`.

### Subscriptions

The subscription module supports:

- Retrieving available plans.
- Creating subscriptions.
- Verifying Razorpay payments.
- Retrieving the current subscription.
- Checking user entitlements.
- Handling payment webhooks.

Configured endpoints include:

| Method | Endpoint                              | Description              |
| ------ | ------------------------------------- | ------------------------ |
| GET    | `/api/subscriptions/plans/`           | Retrieve plans           |
| POST   | `/api/subscriptions/create/`          | Create subscription      |
| POST   | `/api/subscriptions/verify/`          | Verify payment           |
| GET    | `/api/subscriptions/my-subscription/` | Get current subscription |
| POST   | `/api/subscriptions/webhook/`         | Handle Razorpay webhook  |
| GET    | `/api/subscriptions/entitlements/`    | Get usage limits         |

### Admin Dashboard

Administrative functionality includes:

- User management.
- User role management.
- Meeting statistics.
- Processing statistics.
- AI request usage tracking.
- System logs and analytics.

Use the routes configured in `apps/admin_dashboard/urls.py`.

---

## 8. Subscription and Usage Limits

The subscription system controls access to meeting processing features.

Configured entitlements may include:

- Monthly meeting upload allowance.
- Maximum recording duration.
- Maximum upload file size.
- Plan-specific feature access.

The backend validates meeting count, file size, and recording duration before processing.

Deleting a meeting should not restore the user's monthly upload allowance. Usage must be tracked independently from the currently stored meeting records.

Actual plan limits are controlled by the subscription entitlement configuration.

---

## 9. MongoDB Collections

The backend stores application data in MongoDB Atlas.

Main collections include:

| Collection            | Purpose                                    |
| --------------------- | ------------------------------------------ |
| `users`               | User accounts and usage statistics         |
| `meetings`            | Meeting metadata and recording information |
| `transcript_segments` | Timestamped transcript segments            |
| `speakers`            | Speaker labels and names                   |
| `meeting_analysis`    | AI-generated meeting insights              |
| `action_items`        | Dedicated action item records              |
| `processing_jobs`     | Processing status and progress             |
| `subscriptions`       | Subscription information                   |
| `user_settings`       | User preferences                           |
| `calendar_events`     | Calendar-related meeting events            |
| `chat_messages`       | Ask Meeting AI conversations               |
| `ai_request_logs`     | AI request usage records                   |
| `system_logs`         | Application logs                           |
| `system_settings`     | Application configuration                  |

Collection names reflect the current backend implementation.

---

## 10. Error Handling and Processing Status

The processing pipeline tracks the following information:

- Current processing stage.
- Processing progress.
- Processing status.
- Failure stage.
- Failure reason.
- Failure timestamp.
- Completion timestamp.

Possible meeting statuses include:

```text
uploading
processing
completed
failed
```

If processing fails, the backend stores the failure details so that the user can identify the issue and retry processing where supported.

---

## 11. Running the Project Locally

Start the backend:

```powershell
python manage.py runserver 8000
```

Run Django system checks:

```powershell
python manage.py check
```

Apply migrations when required:

```powershell
python manage.py migrate
```

Install updated dependencies when `requirements.txt` changes:

```powershell
pip install -r requirements.txt
```

---

## 12. Security and Configuration

- Authentication is handled using JWT.
- Protected endpoints require authentication.
- Meeting access is restricted to the meeting owner or authorized administrators.
- Subscription entitlements are checked by the backend.
- Environment variables are used for external service credentials.
- MongoDB Atlas is used for persistent application data.
- Uploaded recordings are stored using Cloudinary.

Do not commit secrets, API keys, database credentials, or payment credentials to version control.

---

## 13. Future Improvements

Potential areas for further development include:

- More accurate speaker diarization.
- Improved asynchronous processing using Celery workers.
- Better processing retries and failure recovery.
- Enhanced meeting analytics.
- Additional export formats.
- Improved monitoring and performance optimization.

---

## 14. License

Add the appropriate license information before making this repository publicly available.

---

## 15. Project Summary

The AI Meeting Intelligence Platform transforms audio and video meeting recordings into structured, searchable, and actionable meeting information.

By combining speech recognition, conversational analysis, and large language models, the platform helps users understand meeting discussions, identify decisions, track action items, and access important information without manually reviewing entire recordings.
