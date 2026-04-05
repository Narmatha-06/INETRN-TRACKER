import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, date, timedelta
import os

# --- 1. PAGE CONFIG ---
st.set_page_config(page_title="InternTrack Pro", layout="wide", page_icon="💼")

# --- 2. THE FORCE-REPAIR ENGINE ---
def repair_and_load():
    required_cols = ['User', 'Company', 'Role', 'Location', 'Status', 'Date Applied', 'Deadline', 'Priority', 'Notes', 'Resume Version']
    
    # 1. Create file if missing
    if not os.path.exists('intern_data.csv'):
        pd.DataFrame(columns=required_cols).to_csv('intern_data.csv', index=False)
    
    # 2. Open and force-inject missing columns
    df = pd.read_csv('intern_data.csv')
    changes_made = False
    for col in required_cols:
        if col not in df.columns:
            df[col] = False if col == 'Priority' else ""
            changes_made = True
    
    if changes_made:
        df.to_csv('intern_data.csv', index=False)

    # 3. Final cleanup for the app memory
    df['Date Applied'] = pd.to_datetime(df['Date Applied'], errors='coerce').dt.date
    df['Deadline'] = pd.to_datetime(df['Deadline'], errors='coerce').dt.date
    df['Priority'] = df['Priority'].apply(lambda x: True if str(x).lower() == 'true' else False)
    return df.fillna("")

def load_users():
    if not os.path.exists('users_security.csv'):
        pd.DataFrame(columns=['username', 'question', 'answer']).to_csv('users_security.csv', index=False)
    return pd.read_csv('users_security.csv')

# Initialize
if 'access_granted' not in st.session_state:
    st.session_state.access_granted = False
if 'current_user' not in st.session_state:
    st.session_state.current_user = ""

# Load fresh data
master_df = repair_and_load()

# --- 3. SECURITY GATE ---
def security_gate():
    st.title("💼 InternTrack Pro Access")
    users_df = load_users()
    name_input = st.text_input("Enter Your Name").strip()
    
    if name_input:
        user_record = users_df[users_df['username'].str.lower() == name_input.lower()]
        if not user_record.empty:
            st.info(f"Welcome back, {name_input}!")
            ans_input = st.text_input(f"Security Question: {user_record.iloc[0]['question']}", type="password")
            if st.button("Unlock Dashboard", use_container_width=True):
                if ans_input.lower() == str(user_record.iloc[0]['answer']).lower():
                    st.session_state.access_granted = True
                    st.session_state.current_user = name_input
                    st.rerun()
                else:
                    st.error("Incorrect answer.")
        else:
            st.warning("New User? Set your security question:")
            new_q = st.selectbox("Choose Question", ["Hometown?", "First Pet?", "Favorite Food?"])
            new_a = st.text_input("Set Answer")
            if st.button("Register & Enter", use_container_width=True):
                if new_a:
                    new_user = pd.DataFrame([[name_input, new_q, new_a]], columns=['username', 'question', 'answer'])
                    new_user.to_csv('users_security.csv', mode='a', header=False, index=False)
                    st.session_state.access_granted = True
                    st.session_state.current_user = name_input
                    st.rerun()

# --- 4. MAIN APP (8 TABS) ---
def main_app():
    user = st.session_state.current_user
    st.sidebar.title(f"👤 {user}")
    if st.sidebar.button("Lock App"):
        st.session_state.access_granted = False
        st.rerun()

    # Use the repaired master_df
    user_df = master_df[master_df['User'] == user].copy()

    tabs = st.tabs(["📊 Dashboard", "➕ Add Entry", "📈 Analytics", "⏰ Deadlines", "⭐ Priority", "📝 Notes", "📅 Activity", "⚙️ Settings"])

    with tabs[0]:
        st.header("Job Tracking Ledger")
        edited_df = st.data_editor(user_df, use_container_width=True, key="main_editor", num_rows="dynamic")
        if st.button("💾 Sync & Save All Data", use_container_width=True):
            other_users = master_df[master_df['User'] != user]
            edited_df['User'] = user 
            pd.concat([other_users, edited_df], ignore_index=True).to_csv('intern_data.csv', index=False)
            st.success("Synced!")
            st.rerun()

    with tabs[1]:
        with st.form("new_app", clear_on_submit=True):
            c1, c2 = st.columns(2)
            comp = c1.text_input("Company")
            role = c2.text_input("Role")
            stat = c1.selectbox("Status", ["Applied", "Interview", "Offer", "Rejected", "Ghosted"])
            loc = c2.text_input("Location")
            d_app = c1.date_input("Applied Date", date.today())
            d_dead = c2.date_input("Deadline", date.today() + timedelta(days=14))
            prio = st.checkbox("Mark as Priority?")
            if st.form_submit_button("Add to Tracker"):
                new_row = pd.DataFrame([[user, comp, role, loc, stat, d_app, d_dead, prio, "", "V1"]], 
                                      columns=['User', 'Company', 'Role', 'Location', 'Status', 'Date Applied', 'Deadline', 'Priority', 'Notes', 'Resume Version'])
                new_row.to_csv('intern_data.csv', mode='a', header=False, index=False)
                st.rerun()

    with tabs[2]:
        if not user_df.empty:
            st.plotly_chart(px.pie(user_df, names='Status', title="Application Status"), use_container_width=True)

    with tabs[3]:
        st.header("Upcoming Deadlines")
        st.dataframe(user_df.sort_values('Deadline')[['Company', 'Deadline', 'Status']], use_container_width=True)

    with tabs[4]:
        st.header("⭐ Priority List")
        p_df = user_df[user_df['Priority'] == True]
        st.table(p_df[['Company', 'Role', 'Deadline', 'Status']] if not p_df.empty else pd.DataFrame(columns=['Status'], data=[['No priority items yet.']]))

    with tabs[5]:
        if not user_df.empty:
            sel = st.selectbox("Company", user_df['Company'].unique())
            row_idx = user_df[user_df['Company'] == sel].index[0]
            curr_note = user_df.loc[row_idx, 'Notes']
            new_note = st.text_area("Notes", value=curr_note)
            if st.button("Save Note"):
                master_df.loc[(master_df['User'] == user) & (master_df['Company'] == sel), 'Notes'] = new_note
                master_df.to_csv('intern_data.csv', index=False)
                st.success("Note Saved!")
        else: st.write("Add a job first.")

    with tabs[6]:
        if not user_df.empty:
            act = user_df.groupby('Date Applied').size().reset_index(name='Count')
            st.plotly_chart(px.line(act, x='Date Applied', y='Count', title="Application Streak"), use_container_width=True)

    with tabs[7]:
        st.download_button("Export My Data", user_df.to_csv(index=False), f"{user}_data.csv")
        if st.button("🚨 Clear My Data"):
            master_df[master_df['User'] != user].to_csv('intern_data.csv', index=False)
            st.rerun()

# --- 5. EXECUTION ---
if st.session_state.access_granted:
    main_app()
else:
    security_gate()