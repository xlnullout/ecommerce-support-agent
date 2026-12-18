"""Streamlit login shared by chat and database browser."""

import time

import httpx
import streamlit as st


def clear_session():
    st.session_state.clear()
    st.query_params.clear()


def submit(url):
    try:
        response = httpx.post(
            url.rstrip("/") + "/auth/login",
            json={
                "username": st.session_state.login_name.strip(),
                "password": st.session_state.login_password,
            },
            timeout=10,
            trust_env=False,
        )
        if response.is_success:
            session = response.json()
            session["deadline"] = time.time() + session["expires_in"] - 5
            st.session_state.support_session = session
        else:
            st.session_state.login_error = "登录失败，请检查用户名和密码。"
    except httpx.HTTPError:
        st.session_state.login_error = "暂时无法连接客服服务。"


def require_login(url):
    session = st.session_state.get("support_session")
    if session and session["deadline"] <= time.time():
        clear_session()
        session = None
    if not session:
        st.title("电商客服 · 登录")
        with st.form("login", clear_on_submit=True):
            st.text_input("用户名", key="login_name")
            st.text_input("密码", type="password", key="login_password")
            st.form_submit_button("登录", type="primary", on_click=submit, args=(url,))
        if error := st.session_state.pop("login_error", None):
            st.error(error)
        st.stop()
    st.sidebar.caption(f"当前账号 · {session['username']}")
    st.sidebar.button("退出登录", on_click=clear_session)
    return session
