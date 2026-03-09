import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def clean_social_data(data):
    """
    Clean social media data from either filepath or DataFrame
    Args:
        data: Either a filepath (str) or pandas DataFrame
    """
    # Check if data is a filepath or DataFrame
    if isinstance(data, str):
        # It's a filepath
        df = pd.read_csv(data, dtype={'Post ID': str, 'Account ID': str})
    else:
        # It's already a DataFrame from Google Sheets
        df = data.copy()
        # Ensure correct dtypes
        if 'Post ID' in df.columns:
            df['Post ID'] = df['Post ID'].astype(str)
        if 'Account ID' in df.columns:
            df['Account ID'] = df['Account ID'].astype(str)
    
    # Use Publish time as date
    df['Date'] = pd.to_datetime(df['Publish time'])
    
    # Fill missing numeric values with 0
    numeric_cols = ['Views', 'Reach', 'Likes', 'Shares', 'Follows', 'Comments', 'Saves']
    
    # Replace empty strings with 0 first, then convert to int
    for col in numeric_cols:
        if col in df.columns:
            df[col] = df[col].replace('', 0)  # Replace empty strings
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
    
    # Calculate engagement rate
    df['Total_Engagement'] = df['Likes'] + df['Comments'] + df['Saves'] + df['Shares']
    df['Engagement_Rate'] = (df['Total_Engagement'] / df['Reach'] * 100).round(2)
    df['Engagement_Rate'] = df['Engagement_Rate'].replace([float('inf'), float('-inf')], 0)
    
    # Sort by date
    df = df.sort_values('Date')
    
    return df

def engagement_by_post_type(df):
    # Calculate average engagement rate by post type
    post_type_engagement = df.groupby('Post type')['Engagement_Rate'].mean().sort_values(ascending=True)

    fig = px.bar(
        x=post_type_engagement.values,
        y=post_type_engagement.index,
        orientation='h',
        labels={'x': 'Average Engagement Rate (%)', 'y': 'Post Type'}
    )

    fig.update_traces(marker_color = '#FFB3C6', marker_line_color='white', marker_line_width=1)
    
    return fig

def social_vs_attendance_chart(social_df, attendance_df):
    # Prepare social media data - monthly reach
    attendance_df['date'] = pd.to_datetime(attendance_df['date'])
    social_monthly = social_df.groupby(social_df['Date'].dt.to_period('M').dt.to_timestamp()).agg({
        'Reach': 'sum'
    }).reset_index()
    social_monthly.columns = ['Month', 'Total_Reach']

    # Prepare attendance data - monthly attendance count (only 'Attended')
    attended_only = attendance_df[attendance_df['status'] == 'Attended']
    attendance_monthly = attended_only.groupby(attended_only['date'].dt.to_period('M').dt.to_timestamp()).size().reset_index()
    attendance_monthly.columns = ['Month', 'Total_Attendance']

    # Merge datasets
    merged = social_monthly.merge(attendance_monthly, on='Month', how='outer').fillna(0)

    # Create dual-axis chart
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Scatter(x=merged['Month'], y=merged['Total_Reach'], 
                   name="Instagram Reach", line=dict(color='#FF6B9D', width=3)),
        secondary_y=False
    )

    fig.add_trace(
        go.Scatter(x=merged['Month'], y=merged['Total_Attendance'], 
                   name="Class Attendance", line=dict(color = '#FFB3C6', width=3)),
        secondary_y=True
    )

    fig.update_xaxes(title_text="Month")
    fig.update_yaxes(title_text="Instagram Reach", secondary_y=False)
    fig.update_yaxes(title_text="Class Attendance", secondary_y=True)
    fig.update_layout(hovermode='x unified')
    
    return fig




