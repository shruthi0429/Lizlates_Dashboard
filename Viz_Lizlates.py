import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import plotly.graph_objects as go


def create_monthly_attendance_chart(att_filtered):
    """
    Create line chart showing monthly attendance trends
    """
    
    # Load the master CSV
    df = att_filtered.copy()
    
    # Convert date column to datetime
    df['date'] = pd.to_datetime(df['date'])
    
    # Filter to only people who attended (not no-shows)
    df_attended = df[df['status'] == 'Attended'].copy()
    
    # Create year-month column for grouping
    df_attended['year_month'] = df_attended['date'].dt.to_period('M')
    
    # Count attendees per month
    monthly_attendance = df_attended.groupby('year_month').size().reset_index(name='attendees')
    
    # Convert period back to timestamp for plotting
    monthly_attendance['date'] = monthly_attendance['year_month'].dt.to_timestamp()
    
    # Format month labels (e.g., "Aug 2024")
    monthly_attendance['month_label'] = monthly_attendance['date'].dt.strftime('%b %Y')
    
    # Create the Plotly figure
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=monthly_attendance['month_label'],
        y=monthly_attendance['attendees'],
        mode='lines+markers',
        line=dict(color='#FF6B9D', width=3),
        marker=dict(size=10, color='#FF6B9D', line=dict(color='white', width=2)),
        hovertemplate='<b>%{x}</b><br>Attendees: %{y}<extra></extra>'
    ))
    
    fig.update_layout(
        xaxis_title='Month',
        yaxis_title='Number of Attendees',
        hovermode='x',
        height=600,
        template='plotly_white'
    )
    
    # Show summary stats
    total_attendees = monthly_attendance['attendees'].sum()
    avg_monthly = monthly_attendance['attendees'].mean()
    max_month = monthly_attendance.loc[monthly_attendance['attendees'].idxmax()]
    min_month = monthly_attendance.loc[monthly_attendance['attendees'].idxmin()]
    
    metrics = {
        'total': int(total_attendees),
        'avg_monthly': round(avg_monthly, 1),
        'best_month': max_month['month_label'],
        'best_count': int(max_month['attendees']),
        'slowest_month': min_month['month_label'],
        'slowest_count': int(min_month['attendees'])
    }
    
    return fig, metrics, max_month, min_month


def create_simple_class_size_chart(att_filtered):
    """
    Create simple bar chart showing average people per class
    """
    
    # Load the master CSV
    df = att_filtered.copy()
    
    # Convert date column to datetime
    df['date'] = pd.to_datetime(df['date'])
    
    # Filter to only people who attended
    df_attended = df[df['status'] == 'Attended'].copy()
    
    # Create year-month column
    df_attended['year_month'] = df_attended['date'].dt.to_period('M')
    
    # Count total attendees per month
    monthly_attendees = df_attended.groupby('year_month').size().reset_index(name='total_attendees')
    
    # Count unique classes per month (count unique dates)
    classes_per_month = df_attended.groupby('year_month')['date'].nunique().reset_index(name='num_classes')
    
    # Merge the two
    monthly_stats = monthly_attendees.merge(classes_per_month, on='year_month')
    
    # Calculate average attendees per class
    monthly_stats['avg_per_class'] = monthly_stats['total_attendees'] / monthly_stats['num_classes']
    
    # Format month labels
    monthly_stats['month_label'] = monthly_stats['year_month'].dt.strftime('%b %Y')
    
    # Create the Plotly figure
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=monthly_stats['month_label'],
        y=monthly_stats['avg_per_class'],
        text=monthly_stats['avg_per_class'].apply(lambda x: f'{x:.0f}'),
        textposition='outside',
        marker=dict(color='#FF6B9D', line=dict(color='white', width=1.5)),
        hovertemplate='<b>%{x}</b><br>Avg per Class: %{y:.1f}<extra></extra>'
    ))
    
    fig.update_layout(
        xaxis_title='Month',
        yaxis_title='Average People per Class',
        hovermode='x',
        height=600,
        template='plotly_white'
    )
    
    return fig, monthly_stats



def create_retention_chart(att_filtered):
    """
    Shows what % of first-time attendees came back for more classes
    """
    # Accept either a DataFrame or a filepath (string)
    if isinstance(att_filtered, str):
        df = pd.read_csv(att_filtered)
    else:
        df = att_filtered.copy()
    df['date'] = pd.to_datetime(df['date'])
    df_attended = df[df['status'] == 'Attended'].copy()
    
    # Find each person's first class date
    first_class = df_attended.groupby('name')['date'].min().reset_index()
    first_class.columns = ['name', 'first_date']
    first_class['first_month'] = first_class['first_date'].dt.to_period('M')
    
    # Count total classes per person
    class_counts = df_attended.groupby('name').size().reset_index(name='total_classes')
    
    # Merge
    member_data = first_class.merge(class_counts, on='name')
    
    # Group by first month
    cohorts = member_data.groupby('first_month').agg({
        'name': 'count',  # Total first-timers
        'total_classes': lambda x: (x > 1).sum()  # How many came back
    }).reset_index()
    
    cohorts.columns = ['month', 'first_timers', 'returned']
    cohorts['retention_rate'] = (cohorts['returned'] / cohorts['first_timers'] * 100).round(1)
    cohorts['month_label'] = cohorts['month'].dt.strftime('%b %Y')
    
    # Create Plotly chart
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=cohorts['month_label'],
        y=cohorts['retention_rate'],
        text=cohorts['retention_rate'].apply(lambda x: f'{x:.0f}%'),
        textposition='outside',
        marker_color='#FF6B9D',
        hovertemplate='<b>%{x}</b><br>' +
                      'Retention: %{y:.1f}%<br>' +
                      '<extra></extra>'
    ))
    
    fig.update_layout(
        xaxis_title='Month of First Class',
        yaxis_title='% Who Returned for More Classes',
        yaxis=dict(range=[0, 100], ticksuffix='%'),
        hovermode='x',
        height=500
    )
    
    return fig, cohorts

