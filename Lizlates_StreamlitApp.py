import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from Viz_Lizlates import create_monthly_attendance_chart, create_simple_class_size_chart, create_retention_chart
from SocialMediaMetrics import clean_social_data, engagement_by_post_type, social_vs_attendance_chart
from Events import attendance_by_location, clean_events_data, day_of_week_performance, extract_price_and_visualize

from google.oauth2.service_account import Credentials
import gspread

# Google Sheets connection
@st.cache_data(ttl=600)  # Refresh every 10 minutes
def load_sheet_data(worksheet_name):
    """Load data from Google Sheets"""
    credentials = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=[
            'https://www.googleapis.com/auth/spreadsheets',
            "https://www.googleapis.com/auth/drive"
        ]
    )
    client = gspread.authorize(credentials)
    
    # Open the sheet
    sheet = client.open("LIZLATES Data").worksheet(worksheet_name)
    
    # Get all values
    rows = sheet.get_all_values()
    if not rows:
        return pd.DataFrame()

    hdr = rows[0]
    data = rows[1:]

    # make headers unique: Date, Date -> Date, Date_1
    seen = {}
    unique_hdr = []
    for h in hdr:
        name = h or "unnamed"
        if name in seen:
            seen[name] += 1
            unique_hdr.append(f"{name}_{seen[name]}")
        else:
            seen[name] = 0
            unique_hdr.append(name)

    df = pd.DataFrame(data, columns=unique_hdr)
    return df

def append_to_sheet(worksheet_name, new_row_dict):
    """Append a new row to Google Sheets"""
    credentials = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=[
            'https://www.googleapis.com/auth/spreadsheets',
            "https://www.googleapis.com/auth/drive"
        ]
    )
    client = gspread.authorize(credentials)
    sheet = client.open("LIZLATES Data").worksheet(worksheet_name)
    
    # Get current headers
    headers = sheet.row_values(1)
    
    # Create row matching header order
    row = [new_row_dict.get(h, '') for h in headers]
    
    # Append the row
    sheet.append_row(row)

def update_sheet_data(worksheet_name, dataframe):
    """Replace entire sheet with new dataframe"""
    credentials = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=[
            'https://www.googleapis.com/auth/spreadsheets',
            "https://www.googleapis.com/auth/drive"
        ]
    )
    client = gspread.authorize(credentials)
    sheet = client.open("LIZLATES Data").worksheet(worksheet_name)
    
    # Clear existing data
    sheet.clear()
    
    # Update with new data (including headers)
    sheet.update([dataframe.columns.values.tolist()] + dataframe.values.tolist())

# Load your data from Google Sheets
try:
    attendance_df_raw = load_sheet_data("master_attendance")
    instagram_df_raw = load_sheet_data("lizlates IG metrics")
    events_df_raw = load_sheet_data("classes")
except Exception as e:
    st.error(f"Error loading data: {e}")
    st.stop()

# Apply cleaning functions
instagram_df = clean_social_data(instagram_df_raw)
events_df = clean_events_data(events_df_raw)
attendance_df = attendance_df_raw  

# Page configuration
st.set_page_config(layout='wide')
st.title(":weight_lifting_woman: Lizlates Dashboard",width="stretch", text_alignment="center")

st.markdown("""
    <style>
    /* Make tab font bigger */
    .stTabs [data-baseweb="tab-list"] button [data-testid="stMarkdownContainer"] p {
        font-size: 20px;
        font-weight: 600;
    }
    
    /* Add spacing between tabs */
    .stTabs [data-baseweb="tab-list"] button {
        margin-right: 30px;
    }
    
    /* Optional: Make tab icons bigger */
    .stTabs [data-baseweb="tab-list"] {
        gap: 20px;
    }
    </style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.image("headshot.jpeg", width=200)
    st.markdown("### Liz Aguirre")
    st.markdown("**Founder, LIZLATES**")
    st.write("""
    Hiiii, my name is Liz! I'm a queer, Latina Pilates instructor and business owner with a fierce passion for Pilates and spreading this beautiful, empowering practice to ALL people. I began my Inferno Hot Pilates journey in the summer of 2023 then one year later became an instructor! Little did I know this passion would take over my life in the most amazing way possible. In my class, you can expect high energy, slow controlled movements, some cardio (yes, in Pilates), and an amazing playlist with songs that you can't help but dance or sing to. I can't wait to bring the energy and get you sweating & feeling the burn!❤️‍🔥
    """)

# Create tabs
tab1, tab2, tab3 = st.tabs(["📊 Attendance", "🎉 Events", "📱 Social Media"])

# ==================== TAB 1: ATTENDANCE ====================
with tab1:
    st.subheader("Class Performance Overview")
    
    # Add new attendance form
    with st.expander("➕ Click to Add New Attendance Record"):
        with st.form("new_attendance_form"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                att_date = st.date_input("Class Date")
            
            with col2:
                att_name = st.text_input("Attendee Name")
            
            with col3:
                att_status = st.selectbox("Status", ["Attended", "No Show"])
            
            submitted = st.form_submit_button("Add Attendance")
            
            if submitted:
                # Format date to match existing format
                formatted_date = att_date.strftime('%m/%d/%Y').lstrip('0').replace('/0', '/')
                
                # Create new row dict matching your sheet columns
                new_row = {
                    'date': formatted_date,
                    'name': att_name,
                    'status': att_status
                }
                
                # Append to Google Sheets
                try:
                    append_to_sheet('master_attendance', new_row)
                    st.success(f"✅ Added {att_name} - {att_status}")
                    st.cache_data.clear()  # Clear cache to reload data
                    st.rerun()
                except Exception as e:
                    st.error(f"Error adding attendance: {e}")
    
    st.markdown("---")
    
    # Date range selector (defaults to full range)
    st.subheader("📅 Select Date Range")
    attendance_df['date'] = pd.to_datetime(attendance_df['date'])
    col_a, col_b = st.columns(2)
    with col_a:
        start_date = st.date_input("Start Date", value=attendance_df['date'].min(), key="att_start")
    with col_b:
        end_date = st.date_input("End Date", value=attendance_df['date'].max(), key="att_end")
    
    # Filtered attendance used everywhere in this tab
    att_filtered = attendance_df[
        (attendance_df['date'] >= pd.to_datetime(start_date)) &
        (attendance_df['date'] <= pd.to_datetime(end_date))
    ]

    st.markdown("---")

    # Visualization 1: Monthly attendance trend
    st.subheader("Monthly Attendance Trend")
    fig1, metrics, max_month, min_month = create_monthly_attendance_chart(att_filtered)
    st.plotly_chart(fig1, use_container_width=True)

    st.markdown("---")
    
    # Metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Total Attendees", value=f"{metrics['total']:,}")
    with col2:
        st.metric(label="Avg Monthly", value=f"{metrics['avg_monthly']}")
    with col3:
        st.metric("Best Month", max_month['month_label'], f"{int(max_month['attendees'])} attendees")
    with col4:
        st.metric("Slowest Month", min_month['month_label'], f"{int(min_month['attendees'])} attendees")
    
    st.markdown("---")
    
    # Visualization 2: Topic - Average class size
    st.subheader("Average Class Size by Month")
    st.caption("How many people come to classes each month on average?")

    fig, monthly_stats = create_simple_class_size_chart(att_filtered)
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Visualization 3: Topic - Retention rate
    st.subheader("Attendees Retention Rate")
    st.caption("Each bar shows the percentage of students who attended their first class in that month and came back for at least one more class later")
    fig, data = create_retention_chart(att_filtered)
    st.plotly_chart(fig, use_container_width=True)


# ==================== TAB 2: EVENTS ====================
with tab2:
    st.subheader("Event Performance")

    # Add new event form
    with st.expander("➕ Click to Add New Event"):
        with st.form("new_event_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                new_date = st.date_input("Event Date")
                new_location = st.text_input("Location")
            
            with col2:
                new_time = st.time_input("Start Time")
                new_type = st.text_input("Type (e.g., Free park pop-up, Ticketed ($25))")
            
            new_extra = st.text_area("Extra Details (optional)")
            
            submitted = st.form_submit_button("Add Event")
            
            if submitted:
                formatted_date = new_date.strftime('%m/%d/%Y').lstrip('0').replace('/0', '/')
                formatted_time = new_time.strftime('%I:%M%p').lstrip('0').lower()
            
                # Create new row dict
                new_event = {
                    'DATE': formatted_date,
                    'TIME': formatted_time,
                    'TYPE': new_type,
                    'LOCATION': new_location,
                    'EXTRA': new_extra
                }
                
                # Append to Google Sheets
                try:
                    append_to_sheet('classes', new_event)
                    st.success("✅ Event added!")
                    st.cache_data.clear()
                    st.rerun()
                except Exception as e:
                    st.error(f"Error adding event: {e}")
    
    st.markdown("---")
    
    # Metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Events", len(events_df))
    with col2:
        st.metric("Avg Attendance per Event", int(attendance_df[attendance_df['status'] == 'Attended'].groupby('date').size().mean()))
    with col3:
        st.metric("Free Events", len(events_df[events_df['type'].str.contains('Free', case=False, na=False)]))
    with col4:
        st.metric("Paid Events", len(events_df[~events_df['type'].str.contains('Free', case=False, na=False)]))
    
    st.markdown("---")
    
    # Visualization 1: Event type popularity
    st.subheader("Top 10 Locations by Attendance")
    fig = attendance_by_location(attendance_df, events_df)
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Visualization 2: Location analysis
    st.subheader("Which Days of the Week Led to Higher Attendance?")
    fig = day_of_week_performance(attendance_df, events_df)
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Event list/table
    st.subheader("Attendance According to Event Pricing")
    fig = extract_price_and_visualize(events_df, attendance_df)
    st.plotly_chart(fig, use_container_width=True)


# ==================== TAB 3: SOCIAL MEDIA ====================
with tab3:  
    st.subheader("Social Media Growth & Performance")
    
    # File uploader
    uploaded_file = st.file_uploader("Upload new Instagram CSV to combine with existing data", type="csv")
    
    st.markdown("---")

    # Use loaded Google Sheets data
    df = instagram_df.copy()

    # Combine data if file is uploaded
    if uploaded_file:
        # Clean the uploaded data
        new_data = clean_social_data(uploaded_file)
    
        # Combine with existing data
        combined_df = pd.concat([df, new_data], ignore_index=True)

        # Remove duplicates based on Post ID (keep most recent)
        combined_df = combined_df.drop_duplicates(subset='Post ID', keep='last')

        # Sort by date
        combined_df = combined_df.sort_values('Date')

        # Update Google Sheets with combined data
        try:
            update_sheet_data('lizlates IG metrics', combined_df)
            st.success("✅ New Instagram data uploaded and saved to Google Sheets!")
            st.cache_data.clear()
        except Exception as e:
            st.error(f"Error updating Google Sheets: {e}")

        # Use combined data
        df = combined_df

    # Date range selector
    st.subheader("📅 Select Date Range")
    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input("Start Date", value=df['Date'].min(), key="social_start")

    with col2:
        end_date = st.date_input("End Date", value=df['Date'].max(), key="social_end")

    # Filter data
    filtered_df = df[(df['Date'] >= pd.to_datetime(start_date)) & 
                    (df['Date'] <= pd.to_datetime(end_date))]

    st.markdown("---")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Views", f"{filtered_df['Views'].sum():,}")

    with col2:
        st.metric("Total Reach", f"{filtered_df['Reach'].sum():,}")

    with col3:
        st.metric("Avg Engagement Rate", f"{filtered_df['Engagement_Rate'].mean():.2f}%")

    st.markdown("---")

    # Visualization 1: Engagement rate by post type
    st.subheader("Engagement Rate by Post Type")
    with st.expander("ℹ️ What is Engagement Rate?"):
        st.write("Engagement Rate = (Likes + Comments + Saves + Shares) / Reach × 100")
        st.write("Shows what % of people who saw the post actually engaged with it. Higher = better content quality.")
    fig = engagement_by_post_type(filtered_df)
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Visualization 2: Social media trends
    st.subheader("Top 5 Performing Posts")
    st.caption("Ranked by engagement rate - shows which posts resonated most with your audience.")

    # Get top 5 by engagement rate
    top_posts = filtered_df.nlargest(5, 'Engagement_Rate')[
        ['Date', 'Post type', 'Description', 'Engagement_Rate', 'Reach', 'Likes', 'Comments', 'Saves', 'Permalink']
    ]

    # Display as table
    st.dataframe(
        top_posts,
        column_config={
            "Date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
            "Post type": "Type",
            "Description": st.column_config.TextColumn("Description", width="large"),
            "Engagement_Rate": st.column_config.NumberColumn("Engagement %", format="%.2f%%"),
            "Reach": st.column_config.NumberColumn("Reach", format="%d"),
            "Likes": st.column_config.NumberColumn("Likes", format="%d"),
            "Permalink": st.column_config.LinkColumn("View Post")
        },
        hide_index=True,
        use_container_width=True
    )
    
    st.markdown("---")
    
    # Table
    st.subheader("Social Media Reach vs Class Attendance")
    st.caption("Compare how your Instagram reach (left axis) and class attendance (right axis) have trended over time. Look for correlations between spikes/dips in reach and attendance.")
    fig = social_vs_attendance_chart(filtered_df, attendance_df)
    st.plotly_chart(fig, use_container_width=True)

# Footer
st.markdown("---")
st.caption("LIZLATES Dashboard")