from logging_service import save_daily_log

st.title("Sortie")

if st.button("Save Today"):

    save_daily_log(
        st.session_state.username,
        scores
    )

    st.success("Logged successfully")
