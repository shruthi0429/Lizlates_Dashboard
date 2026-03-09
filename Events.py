import re
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import pandas as pd

def clean_events_data(data):
    # Check if data is a filepath or DataFrame
    if isinstance(data, str):
        # It's a filepath
        df = pd.read_csv(data)
    else:
        # It's already a DataFrame
        df = data.copy()
    
    # Convert date to datetime
    df['date'] = pd.to_datetime(df['DATE'])
    
    # Standardize location names (lowercase, strip whitespace)
    df['location'] = df['LOCATION'].str.strip().str.title()
    
    # Keep relevant columns
    df = df[['date', 'TIME', 'TYPE', 'location', 'EXTRA']]
    df.columns = ['date', 'time', 'type', 'location', 'extra']
    
    return df


def attendance_by_location(attendance_df, events_df):
    attendance_counts = attendance_df[attendance_df['status'] == 'Attended'].groupby('date').size().reset_index()
    attendance_counts.columns = ['date', 'attendance_count']

    attendance_counts['date'] = pd.to_datetime(attendance_counts['date'])
    events_with_attendance = events_df.merge(attendance_counts, on='date', how='left').fillna(0)

    location_performance = events_with_attendance.groupby('location')['attendance_count'].sum().sort_values(ascending=False)

    top_locations = location_performance.nlargest(10)

    fig = px.bar(
        y=top_locations.index,      # Locations on y-axis
        x=top_locations.values,     # Attendance on x-axis
        orientation='h',            # Horizontal
        labels={'x': 'Total Attendance', 'y': 'Location'}
    )

    fig.update_traces(marker_color = '#FF8FAB', marker_line_color='white', marker_line_width=1)
    fig.update_yaxes(autorange='reversed')
    
    return fig

def day_of_week_performance(attendance_df, events_df):
    attendance_counts = attendance_df[attendance_df['status'] == 'Attended'].groupby('date').size().reset_index()
    attendance_counts.columns = ['date', 'attendance_count']

    attendance_counts['date'] = pd.to_datetime(attendance_counts['date'])
    events_with_attendance = events_df.merge(attendance_counts, on='date', how='left').fillna(0)
    events_with_attendance['day_of_week'] = events_with_attendance['date'].dt.day_name()

    # Calculate total attendance by day
    day_performance = events_with_attendance.groupby('day_of_week')['attendance_count'].sum()

    # Order days correctly (Monday to Sunday)
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    day_performance = day_performance.reindex(day_order)

    # Create bar chart
    fig = px.bar(
        x=day_performance.index,
        y=day_performance.values,
        labels={'x': 'Day of Week', 'y': 'Total Attendance'}
    )

    fig.update_traces(marker_color = '#FF8FAB', marker_line_color='white', marker_line_width=1)

    return fig

    import re

def extract_price_and_visualize(events_df, attendance_df):
    # Extract price from TYPE column
    def get_price(type_str):
        if 'Free' in type_str or 'free' in type_str:
            return 0
        # Extract number from ($25) format
        match = re.search(r'\$(\d+)', type_str)
        return int(match.group(1)) if match else 0
    
    events_df['price'] = events_df['type'].apply(get_price)
    attendance_counts = attendance_df[attendance_df['status'] == 'Attended'].groupby('date').size().reset_index()
    attendance_counts.columns = ['date', 'attendance_count']
    attendance_counts['date'] = pd.to_datetime(attendance_counts['date'])

    # Step 2: Merge with events
    events_with_attendance = events_df.merge(attendance_counts, on='date', how='left').fillna(0)

    # Step 3: THEN extract price and analyze
    price_performance = events_with_attendance.groupby('price')['attendance_count'].mean().sort_index()
    
    
    # Create bar chart with categorical x-axis
    fig = px.bar(
        x=price_performance.index.astype(str), 
        y=price_performance.values,
        labels={'x': 'Class Price', 'y': 'Average Attendance'}
    )

    fig.update_traces(marker_color = '#FF8FAB', marker_line_color='white', marker_line_width=1)
    return fig