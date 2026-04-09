import asyncio
import pandas as pd
import plotly.express as px
import torch
import streamlit as st
from datetime import date
from datetime import datetime, timedelta
from pymongo import MongoClient
from threading import Thread
from transformers import pipeline, TextIteratorStreamer



st.set_page_config(page_title="Zoldaa") 
st.logo("Screenshot 2026-03-02 205829.png", size = "large")


# Hide Streamlit's default menu, footer, and header decoration
hide_st_style = """
            <style>
            footer {visibility: hidden;}
            </style>
            """
st.markdown(hide_st_style, unsafe_allow_html=True)





#MongoDB access
db_access = st.secrets.mongo_db_key


# -------------------------------
# DATABASE SETUP
# -------------------------------
client = MongoClient(db_access)  
db = client["Sierra-Nevada"]


# Create collections
signups = db["SignUps"]
period_symptoms = db["PeriodSymptoms"]
cycle_setup_collection = db["CycleSetup"]
cycle_data = db["Cycle_Data"]
cycle_logs = db["Cycle_Logs"]
profiles_collection = db["zoldaa_profiles"]


@st.cache_resource
def load_pipeline():
    # Adding torch_dtype="auto" or "float16" speeds up GPU inference
    return pipeline("text-generation", model="Qwen/Qwen2.5-0.5B-Instruct", dtype=torch.float16)
pipe = load_pipeline()




# -------------------------------
# SESSION STATE INIT
# -------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "need_to_enter_symptoms" not in st.session_state:
    st.session_state.need_to_enter_symptoms = False

# -------------------------------
# CONFIG
# -------------------------------
DEFAULT_SYMPTOMS = [
    "Cramps", "Fatigue", "Bloating", "Mood swings",
    "Back pain", "Migraines", "Sleep problems",
    "Food cravings", "Heavy bleeding"
]
PRE_SELECTED_SYMPTOMS = ["Stress_levels","Libido","Exhaustion"]
# -------------------------------
# DATABASE HELPERS
# -------------------------------
def get_cycle_doc(username):
    return cycle_data.find_one({"ID": username}) or {}

def get_symptom_doc(username):
    return period_symptoms.find_one({"ID": username}) or {}

def save_symptom_library(username, default_symptoms, custom_symptoms, pre_selected_symptoms):
    # Save only the individual lists in the database
    period_symptoms.update_one(
        {"ID": username},
        {
            "$set": {
                "symptom_library.default": default_symptoms,
                "symptom_library.custom": custom_symptoms,
                "symptom_library.pre_selected": pre_selected_symptoms
            }
        },
        upsert=True
    )


def get_all_symptoms(username):
    doc = get_symptom_doc(username)
    lib = doc.get("symptom_library", {})
    return sorted(set(lib.get("default", []) + lib.get("custom", [])))

def save_daily_log(username, symptom_scores):
    today = date.today().isoformat()

    cycle_data.update_one(
        {"ID": username},
        {
            "$set": {f"logs.{today}.symptoms": symptom_scores},
            "$setOnInsert": {"ID": username}
        },
        upsert=True
    )

def load_logs_df(username):
    doc = get_cycle_doc(username)
    logs = doc.get("logs", {})

    rows = []

    for log_date, entry in logs.items():
        symptoms = entry.get("symptoms", {})

        for symptom, score in symptoms.items():
            if score is None:
                continue  # 🔥 DROP nulls early

            rows.append({
                "date": log_date,
                "symptom": symptom,
                "score": score
            })

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)

    # Clean types
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["score"] = pd.to_numeric(df["score"], errors="coerce")

    df = df.dropna(subset=["date", "score"])

    return df

# -------------------------------
# UTILITIES
# -------------------------------
def severity_label(score):
    if score <= 3:
        return "🟢 Mild"
    elif score <= 6:
        return "🟡 Moderate"
    return "🔴 Severe"



# -------------------------------
# AUTH UI
# ------------------------------
def login_signup_page():
    st.markdown(
          """
          <h1 style="color: #EEDAFB; text-align: center; font-family: Generic Serif; letter-spacing: 1px; font-weight: 700; margin-bottom: 0px;">
           ZOLDAA
          </h1>
          <p style="text-align: center; color: #4D0D78; font-size: 14px; margin-top: -10px; margin-bottom: 25px;">
          Stand Tall & Thrive ✨
         </p>
         """, 
         unsafe_allow_html=True
     )

    st.divider() 
    st.image("dope_cover.png")
    login, signup = st.tabs(["Login", "Sign Up"])

    with login:
        user = st.text_input("Username", key="login_user")
        pw = st.text_input("Password", type="password", key="login_pw")
        
        # Passive Consent for UX
        st.caption("By logging in, you agree to ZOLDAA's Terms and Medical Disclaimer.")

        if st.button("Login"):
            if signups.find_one({"Name": user, "Password": pw}):
                st.session_state.logged_in = True
                st.session_state.username = user
                st.session_state.need_to_enter_symptoms = False
                st.rerun()
            else:
                st.error("Invalid credentials")

    with signup:
        user = st.text_input("New Username", key="signup_user")
        pw = st.text_input("New Password", type="password", key="signup_pw")

        # Explicit Consent for Legal Compliance
        st.markdown("---")
        agree_terms = st.checkbox("*I agree to the Privacy Policy & Data Handling*")
        agree_medical = st.checkbox("*I understand ZOLDAA does not provide medical diagnoses*")

        if st.button("Create Account", disabled=not (agree_terms and agree_medical)):
            if signups.find_one({"Name": user}):
                st.error("Username exists")
            else:
                # Adding the Timestamp and Consent flag to your DB
                signups.insert_one({
                    "Name": user, 
                    "Password": pw,
                    "consented": True,
                    "consent_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
                st.session_state.logged_in = True
                st.session_state.username = user
                st.session_state.need_to_enter_symptoms = True
                st.success("Account created.")
                st.session_state.show_cycle_modal = True
                
    if st.session_state.get("show_cycle_modal"):
                cycle_setup()


@st.dialog("Cycle Setup💭")
def cycle_setup():
    cycle_start_date = None
    ask_lmp_date = None
            
    know_cycle = st.radio(
         "Do you know your average cycle length?",
         ["Yes", "No"]
    )

    # Default to 28 days if user doesn't know cycle length, otherwise show user's input
    if know_cycle == "Yes":
        # Save value directly to session state using the 'key' parameter
        st.number_input(
            "Average cycle length (days)", 20, 40, 28, key="temp_cycle_length"
        )
        st.number_input("Average period duration (days)", 2, 10, 5, key="temp_period_duration")

        # Asks if user currently on their period
        cycle_start_question = st.radio("Are you currently on your period?", ["Yes", "No"])

        # Ask when period commenced if positive
        if cycle_start_question == "Yes":
            cycle_start_date = st.date_input("When did your period commence?", key="cycle_start_date")
        else:
            ask_lmp_date = st.date_input("When was your last period?", key="ask_lmp_date")
    else:
        st.session_state.temp_cycle_length = 28
        st.session_state.temp_period_duration = 5  # Default fallback
        st.info("No worries! ✨Zoldaa will start with a standard 28-day baseline and adjust it to fit you perfectly.")

    # Ensure session state values are retrieved correctly
    cycle_start_date = st.session_state.get("cycle_start_date", None)
    ask_lmp_date = st.session_state.get("ask_lmp_date", None)

    if cycle_start_date:
        cycle_start_date = datetime.combine(cycle_start_date, datetime.min.time())

    if ask_lmp_date:
        ask_lmp_date = datetime.combine(ask_lmp_date, datetime.min.time())

    # Handle the form submission
    if st.button("Submit & Start"):
        try:
            # Ensure the cycle length is valid before converting
            temp_cycle_length = st.session_state.get("temp_cycle_length")
            if temp_cycle_length is None or not isinstance(temp_cycle_length, (int, float)):
                st.error("Invalid cycle length entered.")
                return  # Exit the function if invalid value is found

            final_cycle_length = int(float(temp_cycle_length))
            final_duration = int(st.session_state.temp_period_duration)

            # Update MongoDB with cycle data
            cycle_setup_collection.update_one(
                {"Name": st.session_state.username},
                {
                    "$set": {
                        "cycle_length": final_cycle_length,
                        "period_duration": final_duration,
                        "cycle_start_date": cycle_start_date,
                        "ask_lmp_date": ask_lmp_date
                    }
                },
                upsert=True
            )

            # Update the cycle data collection with the same values
            cycle_data.update_one(
                {"ID": st.session_state.username},
                {
                    "$set": {
                        "cycle_length": final_cycle_length,
                        "period_duration": final_duration,
                        "cycle_start_date": cycle_start_date,
                        "ask_lmp_date": ask_lmp_date
                    }
                },
                upsert=True
            )

            st.session_state.show_cycle_modal = False
            st.success(f"Cycle set to {final_cycle_length} days!")
            st.rerun()  # Re-run the app to refresh the UI

        except (ValueError, TypeError):
            st.error("Invalid cycle length entered.")

        
def fatigue():
    fatigue_emoji_placeholder = st.empty()
    st.markdown("Your Energy Levels At The Moment?",text_alignment="center")
    energy_val = st.select_slider(label="Energy",
                              options=[1,2,3,4,5,6,7,8,9,10],
                              value= 1,
                              key = "energy_slider")
    return energy_val
    
    # Update the placeholder at the top of the page with the current selection
    fatigue_emoji_placeholder.markdown(f"## {energy}", text_alignment="center")
    energy_levels(energy)

    

def mood():
    # Create a placeholder for the emoji
    emoji_placeholder = st.empty()
    st.markdown("What's Your Mood like now?", text_alignment= "center")
    st.write(" ")
    mood = st.select_slider(
                label="Mood",
                options=["😡","😠","😖","😞","☹️","😕","😓","😔","😒","😑","😐","🙄"],
                value="😒"
                )

    # Update the placeholder at the top of the page with the current selection
    emoji_placeholder.markdown(f"## {mood}", text_alignment="center")


def migraine():
    st.markdown('<p style = "text-align: center; font-size: 30px;">🤦🏾‍♀️</p>',unsafe_allow_html=True)
    st.markdown("Head Pain Level Right Now?", text_alignment="center")
    # Return value of this widget
    migraine_val = st.select_slider(
        label="Migraine",
        options=[1,2,3,4,5,6,7,8,9,10],
        value=1,
        key = "migraine_slider"
    )
    return migraine_val


def cramps():
    st.markdown('<p style = "text-align: center; font-size: 30px;">⚡</p>',unsafe_allow_html=True)
    st.markdown("How's the cramping?", text_alignment="center", help="1 is very mild, 10 is unbearable")
    # Return value of this widget
    cramps_val = st.select_slider(
        label="Cramps",
        options=[1,2,3,4,5,6,7,8,9,10],
        value=1,
        key = "cramps_slider"
    )
    return cramps_val


def bloating():
    st.markdown('<p style = "text-align: center; font-size: 30px;">🤢</p>',unsafe_allow_html=True)
    st.markdown("How's the bloating right now?", text_alignment="center")
    # Return value of this widget
    bloating_val = st.select_slider(
        label="Bloated",
        options=[1,2,3,4,5,6,7,8,9,10],
        value=1,
        key = "bloat_slider"
    )
    return bloating_val

def sleep():
    st.markdown('<p style = "text-align: center; font-size: 30px;">💤</p>',unsafe_allow_html=True)
    st.markdown("How was your rest last night?", text_alignment="center")
    # Return value of this widget
    sleep_val = st.select_slider(
        label="Sleep",
        options=[1,2,3,4,5,6,7,8,9,10],
        value=1,
        key = "sleep_slider"
    )
    return sleep_val

def food_cravings():
    st.markdown('<p style = "text-align: center; font-size: 30px;">🍔</p>',unsafe_allow_html=True)
    st.markdown("Rate your major snack cravings at the moment", text_alignment="center")
    # Return value of this widget
    food_cravings_val = st.select_slider(
        label="Food Cravings",
        options=[1,2,3,4,5,6,7,8,9,10],
        value=1,
        key = "food_cravings_slider"
    )
    return food_cravings_val

def back_pain():
    st.markdown('<p style = "text-align: center; font-size: 30px;">🙇🏼‍♀️</p>',unsafe_allow_html=True)
    st.markdown("Back pain level at the moment?", text_alignment="center")
    # Return value of this widget
    back_pain_val = st.select_slider(
        label="Back pain",
        options=[1,2,3,4,5,6,7,8,9,10],
        value=1,
        key = "backpain_val"
    )
    return back_pain_val


def heavy_bleeding():
    with st.container():
        st.markdown('<p style="text-align: center; font-size: 30px;">🩸</p>', unsafe_allow_html=True)
        
        # Every number now has an objective "anchor"
        descriptions = {
            1: "Spotting: Just a few drops.",
            2: "Very Light: Product changed 1-2 times/day (mostly clean).",
            3: "Light: Product changed 3 times/day (lightly soiled).",
            4: "Light-Mod: Changing regular products every 6+ hours.",
            5: "Moderate: Changing regular products every 4 hours.",
            6: "Moderate-Heavy: Soaking a regular product every 3 hours.",
            7: "Heavy: Soaking a 'Super' product every 2 hours.",
            8: "Very Heavy: Soaking a 'Super' product every 1 hour.",
            9: "Extreme: Changing products every 30-60 mins + large clots.",
            10: "Danger Zone: Soaking through pads AND tampons simultaneously."
        }
        
        heavy_bleeding_val = st.select_slider(
               label="Select Flow Intensity",
               options=list(descriptions.keys()),
               help="Clinical heavy bleeding is typically 7 or higher."
            )
        
        # Display the objective metric clearly under the slider
        st.info(f"Status| {descriptions[heavy_bleeding_val]}")
        
        clots_button = st.toggle("Clots seen")
        if clots_button:
            st.write("Clots seen!")
        return heavy_bleeding_val


# -------------------------------
# SYMPTOM SETUP
# -------------------------------
# Use this function to allow user select or add custom symptoms, this function already pre-selects symptoms useful for insight
def pick_symptoms():
    st.subheader("Select your symptoms")
    st.caption("We've pre-selected a few key symptoms to help Zoldaa provide better insights.")
    # List to store selected symptoms
    selected_defaults = []

    # Create the columns layout
    cols = st.columns(3)

    # Iterate over both DEFAULT_SYMPTOMS and PRE_SELECTED_SYMPTOMS
    all_symptoms = PRE_SELECTED_SYMPTOMS +  DEFAULT_SYMPTOMS # Combine both lists

    for i, symptom in enumerate(all_symptoms):
        with cols[i % 3]:
            # Preselect symptoms from PRE_SELECTED_SYMPTOMS
            is_preselected = symptom in PRE_SELECTED_SYMPTOMS
            if st.checkbox(symptom, value=is_preselected):  # Preselect based on whether the symptom is in PRE_SELECTED_SYMPTOMS
                selected_defaults.append(symptom)
    
    # Divider and custom symptom input field
    st.divider()
    custom_symptom = st.text_input("Add a custom symptom")

    if st.button("Save Symptoms"):
        custom_list = []
        if custom_symptom.strip():
            custom_list.append(custom_symptom.strip().title())
            selected_defaults.extend(custom_list)  # Add custom symptoms to the selected list
            st.write("Selected Symptoms:", selected_defaults)
            # Save to session state for the creator function to access
            st.session_state.final_symptoms = selected_defaults
        save_symptom_library(
            st.session_state.username,
            selected_defaults,
            custom_list,
            is_preselected
        )

        st.session_state.need_to_enter_symptoms = False
        st.success("Symptoms saved")
        st.rerun()


# -------------------------------
# TABS
# -------------------------------

def today_tab():
    symptoms = get_all_symptoms(st.session_state.username)

    if not symptoms:
        st.warning("No symptoms configured")
        pick_symptoms()
        return

    st.subheader("Journal Symptoms", divider="rainbow")

    scores = {}

    for symptom in symptoms:
        if symptom == "Fatigue":
            scores[symptom] = fatigue()
        elif symptom == "Bloating":
            scores[symptom] = bloating()
        elif symptom == "Sleep problems":
            scores[symptom] = sleep()
        elif symptom == "Back pain":
            scores[symptom] = back_pain()
        elif symptom == "Food cravings":
            scores[symptom] = food_cravings()
        elif symptom == "Cramps":
            scores[symptom] = cramps()
        elif symptom == "Heavy bleeding":
            scores[symptom] = heavy_bleeding()
        elif symptom == "Mood swings":
            scores[symptom] = mood()
        elif symptom == "Migraines":
            scores[symptom] = migraine()
        else:
            score = st.slider(symptom, 0, 10, 0)
            scores[symptom] = score
            st.caption(severity_label(score))

    if st.button("Save Today"):
        save_daily_log(st.session_state.username, scores)
        st.success("Logged successfully")

def metrics_tab():
    df = load_logs_df(st.session_state.username)

    if df.empty:
        st.info("No data yet")
        return

    symptom = st.selectbox("Select symptom", sorted(df["symptom"].unique()))

    filtered = df[df["symptom"] == symptom].sort_values("date")

    if filtered["date"].nunique() == 1:
        # 🔥 Single day → bar chart
        st.bar_chart(filtered.set_index("symptom")["score"])
    else:
        # 🔥 Multi-day → line chart
        st.line_chart(filtered.set_index("date")["score"])


def insights_tab():
    df = load_logs_df(st.session_state.username)

    if df.empty:
        st.info("No insights yet")
        return

    st.subheader("Insights")

    avg_scores = df.groupby("symptom")["score"].mean()

    for symptom, avg in avg_scores.items():
        if avg >= 7:
            st.error(f"{symptom} has been consistently severe")
        elif avg >= 4:
            st.warning(f"{symptom} shows moderate recurring intensity")
        else:
            st.success(f"{symptom} remains mild")


def filter_logs_by_date(logs, date_range):
    """Filter logs based on the selected date range."""
    today = datetime.today()
    if date_range == "This Week":
        start_date = today - timedelta(days=7)
    elif date_range == "Last 6 Months":
        start_date = today - timedelta(weeks=26)
    elif date_range == "Last 1 Year":
        start_date = today - timedelta(days=365)
    else:
        start_date = today  # Default to today if no range is selected

    # Filter the logs based on the date range
    filtered_data = []
    for log_date, symptoms in logs.items():
        log_date_obj = datetime.strptime(log_date, "%Y-%m-%d")
        if log_date_obj >= start_date:
            for symptom, rating in symptoms['symptoms'].items():
                filtered_data.append({
                    'Date': log_date,
                    'Symptom': symptom,
                    'Severity': rating
                })
    return filtered_data

def symptoms_insights():
    """Function to display symptom logs and generate insights."""
    # Access the user data
    user_data = cycle_data.find_one({"ID": st.session_state.username})

    # Ensure data exists
    if user_data and 'logs' in user_data:
        logs = user_data['logs']
        
        # Date range filter
        date_range = st.selectbox("Select Date Range", ["This Week", "Last 6 Months", "Last 1 Year"])
        
        # Filter logs based on the selected date range
        filtered_data = filter_logs_by_date(logs, date_range)

        # Convert to DataFrame for easier manipulation
        if filtered_data:
            df = pd.DataFrame(filtered_data)

            # Check if there is data to plot
            if not df.empty:
                st.subheader(f"Symptom Ratings In {date_range}")
                
                # Aggregate symptoms by date
                symptoms_trends = df.groupby(['Symptom', 'Date']).agg({'Severity': 'mean'}).reset_index()

                # Create an interactive plot with Plotly
                fig = px.line(symptoms_trends, x="Date", y="Severity", color="Symptom",
                              #title="Symptom Severity Over Time",
                              labels={"Severity": "Severity (0-10)", "Date": "Date"},
                              markers=True)

                # Update the layout for better readability
                fig.update_layout(xaxis_title="Date", yaxis_title="Severity (0-10)",
                                  legend_title="Symptoms", template="plotly_dark")
                st.plotly_chart(fig)

            else:
                st.warning("No symptom data available for visualization.")
        else:
            st.warning("No logs found for the selected date range.")
    else:
        st.warning("No logs available for this user.")

# %%% UPDATE TO DISPLAY CYCLE PHASE & DATE
def update_cycle_data(username, current_day, cycle_phase):
    today_str = datetime.now().strftime("%Y-%m-%d")

    cycle_data.update_one(
        {"ID": username},
        {
            "$set": {
                f"logs.{today_str}.day_in_cycle": current_day,
                f"logs.{today_str}.phase": cycle_phase,
                f"logs.{today_str}.updated_at": datetime.now()
            }
        },
        upsert=True  # ensures logs field is created if it doesn't exist
    )

# %%%%%%%% SNIPPETS FOR DISPLAYING PERIOD INSIGHTS
def get_cycle_day(last_period_date, cycle_length):
    today = datetime.now().date()
    days_diff = (today - last_period_date).days
    current_day = (days_diff % cycle_length) + 1
    return current_day

def get_cycle_phase(current_day, cycle_length):
    if current_day <= 5:
        return "Menstrual Phase"
    elif current_day <= 13:
        return "Follicular Phase"
    elif current_day == 14:
        return "Ovulation Phase"
    else:
        return "Luteal Phase"


# %%%%%%%%
def show_cycle_ux():
    user_profile = cycle_data.find_one({"ID": st.session_state.username})

    if not user_profile:
        st.error("User not found")
        return

    last_period_date = user_profile.get("last_period_start")
    cycle_len = user_profile.get("cycle_length", 28)

    if not last_period_date:
        st.warning("Please enter your last period start date to proceed.")
        

    # Ensure correct type (Mongo may return datetime)
    if isinstance(last_period_date, datetime):
        last_period_date = last_period_date.date()

    current_day = get_cycle_day(last_period_date, cycle_len)
    cycle_phase = get_cycle_phase(current_day, cycle_len)

    update_cycle_data(st.session_state.username, current_day, cycle_phase)

    st.metric(label="Day in Cycle", value=f"Day {current_day}")
    st.metric(label="Current Phase", value=cycle_phase)


# Function to calculate the cycle phase
def calculate_cycle_phase(cycle_start_date, cycle_length, current_date):
    cycle_day = (current_date - cycle_start_date).days % cycle_length
    phases = {
        "Follicular": (1, 14),
        "Ovulation": (14, 17),
        "Luteal": (17, 28)
    }
    
    for phase, (start_day, end_day) in phases.items():
        if start_day <= cycle_day < end_day:
            return cycle_day + 1, f"Day {cycle_day + 1} - {phase} Phase"
    return cycle_day + 1, f"Day {cycle_day + 1} - Unknown Phase"

# Function to calculate the days to next period
def days_to_next_period(cycle_start_date, cycle_length, current_date):
    next_period = cycle_start_date + timedelta(days=cycle_length)
    days_left = (next_period - current_date).days
    return days_left

# Main function to display metrics
def display_menstrual_cycle_metrics():
    # Get user data from MongoDB
    user_data = cycle_data.find_one({"ID": st.session_state.username})
    
    if user_data:
                # Extract necessary information from user data
                cycle_start_date = user_data.get("cycle_start_date")  # No need for .get() on datetime
                cycle_length = user_data.get("cycle_length", 28)
    
    if cycle_start_date:
                # If cycle_start_date is already a datetime object, no need to parse it
                if isinstance(cycle_start_date, datetime):
                            pass  # It’s already a datetime object, no need to convert it
                elif isinstance(cycle_start_date, str):  
                            # In case it’s still a string
                            cycle_start_date = datetime.fromisoformat(cycle_start_date[:-1])
                else:
                            st.warning("Cycle start date is in an unexpected format!")
                            return
    else:
        st.warning("Cycle start date is missing!")
        return
    
    # Get today's date
    current_date = datetime.now()

    # Calculate cycle day and phase
    cycle_day, cycle_phase = calculate_cycle_phase(cycle_start_date, cycle_length, current_date)
    
    # Calculate days to next period
    days_left = days_to_next_period(cycle_start_date, cycle_length, current_date)
    
    # Display the metrics on Streamlit
    st.title(f"{st.session_state.username}'s Menstrual Cycle Overview")

    st.metric("Current Cycle Day", f"Day {cycle_day}", delta=None)
    st.metric("Cycle Phase", cycle_phase, delta=None)
    st.metric("Days to Next Period", f"{days_left} days", delta=None)
    else:
        st.warning(f"No data found for user")



# -------------------------------
# MAIN APP
# -------------------------------
def landing_page():
    st.markdown(
          """
          <h1 style="
          color: #EEDAFB; 
          text-align: center; 
          font-family: Generic Serif; 
          letter-spacing: 1px;
          font-weight: 700;
          margin-bottom: 0px;
          ">
           ZOLDAA
          </h1>
          <p style="
          text-align: center; 
          color: #4D0D78; 
          font-size: 14px; 
          margin-top: -10px;
          margin-bottom: 25px;
          ">
          Stand Tall & Thrive ✨
         </p>
         """, 
         unsafe_allow_html=True
     )

    st.divider()  
    app = st.sidebar.selectbox("Menu",["📝 Journals","🧭 Metrics", "🧠Insights","✨ Ask Kyma", "🌏 About","❌ Log Out"])

    if app == "📝 Journals":
        today_tab()
    elif app == "🧭 Metrics":
        metrics_tab()
    elif app == "🧠Insights":
        #symptoms_insights()
        display_menstrual_cycle_metrics()
    elif app == "✨ Ask Kyma":
        if "messages" not in st.session_state:
            st.session_state.messages = []

        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])


        # ... (History initialization and display code) ...

        if prompt := st.chat_input("✨ Ask Kyma",accept_file = True,):
            user_input = prompt.text
            st.session_state.messages.append({"role": "user", "content": user_input})
            with st.chat_message("user"):
                st.markdown(user_input)
                # Optional: Handle uploaded files if any
                if prompt.files:
                    st.caption(f"📎 {len(prompt.files)} file(s) uploaded")


            with st.chat_message("assistant",avatar = "👱🏽‍♀️"):
                # Setup for streaming
                streamer = TextIteratorStreamer(pipe.tokenizer, skip_prompt=True, skip_special_tokens=True)
        
                # Prepare arguments
                messages = st.session_state.messages # Use full history for context
                generation_kwargs = dict(
                    text_inputs=messages, 
                    streamer=streamer,
                    max_new_tokens=512,
                    do_sample=True,
                    temperature=0.7,
                    top_p=0.9
                )

                # Run generation in a background thread to prevent UI blocking
                thread = Thread(target=pipe, kwargs=generation_kwargs)
                thread.start()

                # Display the stream
                full_response = st.write_stream(streamer)

            st.session_state.messages.append({"role": "assistant", "content": full_response})

    elif app == "🌏 About":
        st.image("group_of_women.png")
        st.caption ("_❤️AI-Driven Healthcare, Accessible and Affordable for Every lady_",text_alignment="center")
        st.write("Every lady deserves access to quality healthcare, no matter where she lives. We're on a mission to make affordable, world-class care available to women & girls across Africa and beyond. It's time to prioritize women's health, globally.")
        st.image("iron_lady.png")
        st.caption ("_...built with 💜 4rm ZOLDAA_",text_alignment = "center")
        st.write("Together, we can make women's health a priority, and ensure that every woman is empowered with the knowledge and resources she needs to thrive")

        st.markdown("""
                         ---
                         📩 We would love to hear your thoughts (gilcare.com@gmail.com)
                                          """)
    elif app == "❌ Log Out":
        st.session_state.logged_in = False
        st.rerun()        

if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False

def main():
    if not st.session_state.logged_in:
        login_signup_page()
    elif st.session_state.need_to_enter_symptoms:
        pick_symptoms()
    else:
        landing_page()

if __name__ == "__main__":
    main()

