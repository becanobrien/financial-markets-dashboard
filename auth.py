
import streamlit as st
from database import get_supabase


def get_user():
    try:
        response = get_supabase().auth.get_user()
        return response.user if response else None
    except Exception:
        return None


def show_auth():

    st.header("Your Research Account")

    user = get_user()

    if user:
        st.success("You are signed in.")
        st.write(f"Email: {user.email}")

        if st.button("Sign Out"):
            try:
                get_supabase().auth.sign_out()
                st.session_state.pop("supabase_client", None)
                st.rerun()
            except Exception:
                st.error("Unable to sign out. Please try again.")

        return

    st.caption(
        "Create an account to save your market research, "
        "watchlist and portfolio."
    )

    login_tab, signup_tab = st.tabs(
        ["Sign In", "Create Account"]
    )

    with login_tab:

        with st.form("login_form"):

            email = st.text_input("Email Address")

            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button("Sign In")

        if submitted:

            if not email or not password:
                st.warning("Enter your email and password.")

            else:
                try:
                    response = get_supabase().auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })

                    if response.session:
                        st.rerun()
                    else:
                        st.warning("Unable to establish a session.")

                except Exception:
                    st.error(
                        "Sign-in failed. Check your credentials "
                        "and confirm your email address."
                    )

    with signup_tab:

        with st.form("signup_form"):

            new_email = st.text_input("Email Address")

            new_password = st.text_input(
                "Create Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            register = st.form_submit_button(
                "Create Account"
            )

        if register:

            if not new_email:
                st.warning("Enter your email address.")

            elif len(new_password) < 12:
                st.warning(
                    "Use a password with at least 12 characters."
                )

            elif new_password != confirm_password:
                st.warning("Passwords do not match.")

            else:
                try:
                    response = get_supabase().auth.sign_up({
                        "email": new_email.strip(),
                        "password": new_password,
                        "options": {
                            "email_redirect_to": st.secrets["supabase"].get(
    "redirect_url",
    "https://becan-markets.streamlit.app"
)
                        }
                    })

                    if response.session:
                        st.rerun()
                    else:
                        st.success(
                            "If registration is available, "
                            "check your email to confirm your account."
                        )

                except Exception:
                    st.error(
                        "Registration failed. Please try again later."
                    )


def require_login():

    user = get_user()

    if user is None:
        st.info("Sign in to access your personal research.")
        show_auth()
        return False

    return True
