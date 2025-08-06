import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import json

# Configure Streamlit
st.set_page_config(
    page_title="Complaint Management System",
    page_icon="🎫",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Base URL
API_BASE_URL = "http://localhost:8000"

# Session state initialization
if 'token' not in st.session_state:
    st.session_state.token = None
if 'user_info' not in st.session_state:
    st.session_state.user_info = None
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

def make_api_request(endpoint, method="GET", data=None, headers=None):
    """Make API request with error handling"""
    url = f"{API_BASE_URL}{endpoint}"
    
    if headers is None:
        headers = {}
    
    if st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "POST":
            response = requests.post(url, json=data, headers=headers)
        elif method == "PUT":
            response = requests.put(url, json=data, headers=headers)
        
        if response.status_code == 401:
            st.session_state.token = None
            st.session_state.user_info = None
            st.error("Session expired. Please login again.")
            return None
        
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"API Error: {str(e)}")
        return None

def login_page():
    """Login and Registration Page"""
    st.title("🎫 Complaint Management System")
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        st.subheader("Login")
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login")
            
            if submit:
                data = {
                    "username": username,
                    "password": password
                }
                
                response = requests.post(f"{API_BASE_URL}/token", data=data)
                
                if response.status_code == 200:
                    token_data = response.json()
                    st.session_state.token = token_data["access_token"]
                    st.success("Login successful!")
                    st.rerun()
                else:
                    st.error("Invalid credentials")
    
    with tab2:
        st.subheader("Register")
        with st.form("register_form"):
            reg_username = st.text_input("Username", key="reg_username")
            reg_email = st.text_input("Email", key="reg_email")
            reg_full_name = st.text_input("Full Name", key="reg_full_name")
            reg_password = st.text_input("Password", type="password", key="reg_password")
            reg_submit = st.form_submit_button("Register")
            
            if reg_submit:
                data = {
                    "username": reg_username,
                    "email": reg_email,
                    "full_name": reg_full_name,
                    "password": reg_password
                }
                
                result = make_api_request("/register", "POST", data)
                if result:
                    st.success("Registration successful! Please login.")

def chatbot_interface():
    """AI Chatbot Interface"""
    st.header("🤖 AI Support Chatbot")
    
    # Chat container
    chat_container = st.container()
    
    # Display chat history
    with chat_container:
        for message in st.session_state.chat_history:
            if message["is_bot"]:
                with st.chat_message("assistant"):
                    st.write(message["content"])
            else:
                with st.chat_message("user"):
                    st.write(message["content"])
    
    # Chat input
    user_input = st.chat_input("Type your message here...")
    
    if user_input:
        # Add user message to history
        st.session_state.chat_history.append({
            "content": user_input,
            "is_bot": False
        })
        
        # Send to API
        data = {"message": user_input}
        result = make_api_request("/chat", "POST", data)
        
        if result:
            # Add bot response to history
            st.session_state.chat_history.append({
                "content": result["message"],
                "is_bot": True
            })
            
            st.rerun()

def ticket_management():
    """Ticket Management Interface"""
    st.header("🎫 My Tickets")
    
    # Create new ticket
    with st.expander("Create New Ticket"):
        with st.form("create_ticket"):
            title = st.text_input("Ticket Title")
            description = st.text_area("Description")
            submit = st.form_submit_button("Create Ticket")
            
            if submit and title and description:
                data = {
                    "title": title,
                    "description": description
                }
                result = make_api_request("/tickets", "POST", data)
                if result:
                    st.success("Ticket created successfully!")
                    st.rerun()
    
    # Display existing tickets
    tickets = make_api_request("/tickets")
    
    if tickets:
        for ticket in tickets:
            with st.expander(f"#{ticket['id']} - {ticket['title']}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**Status:** {ticket['status'].replace('_', ' ').title()}")
                    st.write(f"**Priority:** {ticket['priority'].title()}")
                
                with col2:
                    st.write(f"**Category:** {ticket['category'].title()}")
                    st.write(f"**Created:** {ticket['created_at'][:10]}")
                
                with col3:
                    if st.button(f"View Chat", key=f"chat_{ticket['id']}"):
                        view_ticket_chat(ticket['id'])
                
                st.write(f"**Description:** {ticket['description']}")

def view_ticket_chat(ticket_id):
    """View chat history for a specific ticket"""
    st.subheader(f"Chat History - Ticket #{ticket_id}")
    
    chat_messages = make_api_request(f"/chat/{ticket_id}")
    
    if chat_messages:
        for message in chat_messages:
            if message["is_bot_response"]:
                with st.chat_message("assistant"):
                    st.write(message["message"])
            else:
                with st.chat_message("user"):
                    st.write(message["message"])

def admin_dashboard():
    """Admin Dashboard"""
    st.header("👨‍💼 Admin Dashboard")
    
    # Get analytics data
    analytics = make_api_request("/admin/analytics")
    
    if analytics:
        # Key metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Tickets", analytics["total_tickets"])
        
        with col2:
            st.metric("Resolved Tickets", analytics["resolved_tickets"])
        
        with col3:
            st.metric("Pending Tickets", analytics["pending_tickets"])
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            # Category distribution
            if analytics["category_distribution"]:
                fig_cat = px.pie(
                    values=list(analytics["category_distribution"].values()),
                    names=list(analytics["category_distribution"].keys()),
                    title="Tickets by Category"
                )
                st.plotly_chart(fig_cat, use_container_width=True)
        
        with col2:
            # Priority distribution
            if analytics["priority_distribution"]:
                fig_pri = px.bar(
                    x=list(analytics["priority_distribution"].keys()),
                    y=list(analytics["priority_distribution"].values()),
                    title="Tickets by Priority"
                )
                st.plotly_chart(fig_pri, use_container_width=True)
    
    # All tickets management
    st.subheader("All Tickets")
    all_tickets = make_api_request("/admin/tickets")
    
    if all_tickets:
        df = pd.DataFrame(all_tickets)
        
        # Add filters
        col1, col2, col3 = st.columns(3)
        
        with col1:
            status_filter = st.selectbox("Filter by Status", ["All"] + list(df['status'].unique()))
        
        with col2:
            priority_filter = st.selectbox("Filter by Priority", ["All"] + list(df['priority'].unique()))
        
        with col3:
            category_filter = st.selectbox("Filter by Category", ["All"] + list(df['category'].unique()))
        
        # Apply filters
        filtered_df = df.copy()
        if status_filter != "All":
            filtered_df = filtered_df[filtered_df['status'] == status_filter]
        if priority_filter != "All":
            filtered_df = filtered_df[filtered_df['priority'] == priority_filter]
        if category_filter != "All":
            filtered_df = filtered_df[filtered_df['category'] == category_filter]
        
        # Display tickets
        for _, ticket in filtered_df.iterrows():
            with st.expander(f"#{ticket['id']} - {ticket['title']} ({ticket['status']})"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Priority:** {ticket['priority']}")
                    st.write(f"**Category:** {ticket['category']}")
                    st.write(f"**Created:** {ticket['created_at'][:10]}")
                
                with col2:
                    new_status = st.selectbox(
                        "Update Status",
                        ["registered", "in_progress", "under_review", "resolved", "escalated"],
                        index=["registered", "in_progress", "under_review", "resolved", "escalated"].index(ticket['status']),
                        key=f"status_{ticket['id']}"
                    )
                    
                    if st.button(f"Update", key=f"update_{ticket['id']}"):
                        result = make_api_request(f"/admin/tickets/{ticket['id']}/status", "PUT", {"status": new_status})
                        if result:
                            st.success("Status updated!")
                            st.rerun()
                
                st.write(f"**Description:** {ticket['description']}")

def main():
    """Main application"""
    if not st.session_state.token:
        login_page()
    else:
        # Sidebar navigation
        st.sidebar.title("Navigation")
        
        # Check if user is admin (simplified check)
        is_admin = st.sidebar.checkbox("Admin Mode", help="Toggle admin features")
        
        if is_admin:
            page = st.sidebar.selectbox(
                "Select Page",
                ["Chatbot", "My Tickets", "Admin Dashboard"]
            )
        else:
            page = st.sidebar.selectbox(
                "Select Page",
                ["Chatbot", "My Tickets"]
            )
        
        # Logout button
        if st.sidebar.button("Logout"):
            st.session_state.token = None
            st.session_state.user_info = None
            st.session_state.chat_history = []
            st.rerun()
        
        # Page routing
        if page == "Chatbot":
            chatbot_interface()
        elif page == "My Tickets":
            ticket_management()
        elif page == "Admin Dashboard":
            admin_dashboard()

if __name__ == "__main__":
    main()
