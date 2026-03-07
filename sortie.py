import streamlit as st
from logs import save_daily_log

st.title("Sortie")


def main():
    if st.button("Save Today"):
        save_daily_log(
        st.session_state.username,
        scores
           )

    st.success("Logged successfully")


if __name__ == "__main__":
    main()
