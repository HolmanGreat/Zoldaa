<p align="center">
  <img src="Screenshot 2026-03-02 205829.png" alt="Zoldaa Logo" width="200">
</p>

<h1 align="center">Zoldaa</h1>

<p align="center">
  Stand Tall & Thrive ✨
</p>

# Zoldaa

**Stand Tall & Thrive ✨**

Zoldaa is a women’s wellness and menstrual-cycle tracking web app built with [Streamlit](https://streamlit.io/). It helps users record daily symptoms, follow their cycle, review symptom trends, and explore wellness information through an AI-powered chat assistant.

> Zoldaa is a wellness and tracking tool, not a medical device. It does not diagnose conditions or replace professional medical advice.

## Features

- **Account access** — sign up and log in with a username and password.
- **Cycle setup** — enter cycle information to personalize cycle-day and phase estimates.
- **Daily symptom journal** — rate symptoms such as cramps, fatigue, bloating, migraines, sleep difficulties, cravings, and bleeding intensity.
- **Personal symptom library** — select symptoms and add custom ones.
- **Cycle overview** — view the estimated cycle day, phase, and next period date.
- **Symptom insights** — explore symptom history, trends, and possible patterns in your logs.
- **AI wellness chat (Kyma)** — ask wellness-related questions through a locally loaded Hugging Face text-generation model.
- **Care resources** — access the linked doctor-care resource.

## Tech stack

- Python
- Streamlit
- MongoDB / PyMongo
- Pandas and Plotly
- PyTorch and Hugging Face Transformers
- Qwen2.5-0.5B-Instruct for local text generation

The repository also contains a Parlant/LiteLLM scheduling-agent prototype in `kyma.py` and `testbot.py`.

## Getting started

### Prerequisites

- Python 3.10+ recommended
- A MongoDB database and connection URI
- Git

The first run may download the Hugging Face model, so allow time and disk space for the model cache. PyTorch inference can benefit from a compatible GPU, but CPU execution may be slower.

### 1. Clone the repository

```bash
git clone https://github.com/HolmanGreat/Zoldaa.git
cd Zoldaa
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Activate it:

**macOS / Linux**
```bash
source .venv/bin/activate
```

**Windows (PowerShell)**
```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Streamlit secrets

Create the following file:

```text
.streamlit/secrets.toml
```

Add your MongoDB connection URI:

```toml
mongo_db_key = "mongodb+srv://<username>:<password>@<cluster>/<database>"
```

The main application reads `mongo_db_key` from Streamlit secrets and connects to the `Sierra-Nevada` database. It uses collections for sign-ups, cycle setup, symptom logs, and user profiles.

The Parlant/LiteLLM prototype also references these secrets:

```toml
huggingface_api_key = "your_huggingface_api_key"
litellm_api_key = "your_litellm_api_key"
```

Only configure those keys if you are working with the prototype or the related integrations. Never commit `secrets.toml` or real credentials to version control.

### 5. Run the app

The current main Zoldaa application is `zoldaa.py`:

```bash
streamlit run zoldaa.py
```

Streamlit will print a local URL (usually `http://localhost:8501`) where you can open the app in your browser.

## Using Zoldaa

1. Open the app and create an account.
2. Complete the cycle setup with the information you know.
3. Choose the symptoms you want to track.
4. Record your symptom levels in **Journals**.
5. Visit **Insights** to review cycle estimates and symptom history.
6. Open **Ask Kyma** to chat with the assistant.

Cycle estimates are based on the information entered and may not reflect an individual’s actual cycle. Predictions should not be used as contraception or for medical decision-making.

## Project structure

```text
Zoldaa/
├── .devcontainer/                 # Development container configuration
├── .streamlit/                   # Streamlit configuration/secrets location
├── app.py                        # Earlier Streamlit app (Aurora)
├── berry.py                      # Additional/alternate app implementation
├── zoldaa.py                     # Main Zoldaa Streamlit application
├── insights.py                   # Cycle-phase and symptom-insight helpers
├── kyma.py                       # Parlant appointment-agent prototype
├── testbot.py                    # Parlant/LiteLLM bot prototype
├── requirements.txt               # Python dependencies
└── *.png                          # App illustrations and branding assets
```

`zoldaa.py` is the recommended entry point for the Zoldaa app. `app.py` and `berry.py` are separate/older app variants and may have different behavior.

## Configuration and data

Zoldaa stores user and cycle data in MongoDB. The application expects a MongoDB connection string in Streamlit secrets and creates or accesses collections in the `Sierra-Nevada` database.

For local development, keep credentials in `.streamlit/secrets.toml`. For deployment, use the platform’s secret-management feature and restrict database access to the minimum required.

## Development notes

- Install dependencies from `requirements.txt`.
- Run the app using `streamlit run zoldaa.py`.
- The repository currently does not document an automated test suite. Validate changes manually in the Streamlit app unless tests are added.
- Some files contain experimental or prototype code; confirm which app entry point you intend to maintain before making changes.

## Security and privacy

This project handles sensitive wellness information. Before deploying it for real users:

- Use secure password hashing; do not store raw passwords.
- Enforce HTTPS and secure session handling.
- Protect MongoDB with least-privilege credentials and network restrictions.
- Add clear privacy, retention, and deletion policies.
- Review the handling of health-related data and applicable legal requirements.
- Do not commit API keys, database URIs, or user data.

## Contributing

Contributions, bug reports, and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch:
   ```bash
   git checkout -b feature/your-feature
   ```
3. Make and test your changes.
4. Commit with a clear message.
5. Open a pull request describing the change and any relevant screenshots or testing notes.

## License

No license file is currently specified in the repository. Unless a license is added, the default copyright rules apply and reuse should be treated as not expressly licensed.

---

Made with care for women’s wellness. **Stand Tall & Thrive.**
