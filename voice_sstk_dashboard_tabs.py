"""
Voice Department Order Processing Dashboard with Tabbed Interface
Streamlit app that displays Voice order processing data in multiple tabs

Created for Voice Department Order Processing system
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime, timedelta
import os


# Set page configuration
st.set_page_config(
    page_title="Voice Department Order Processing",
    page_icon="🎤",
    layout="wide"
)

@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_data():
    """Load all CSV data files"""
    data = {}
    
    # Define all data files
    files = {
        'picked_raw': 'voice_picked_results.csv',
        'remaining_raw': 'voice_remaining_results.csv',
        'picked_by_section': 'voice_picked_by_section.csv',
        'hourly_breakdown': 'voice_hourly_breakdown.csv',
        'daily_totals': 'voice_daily_totals.csv',
        'remaining_by_section': 'voice_remaining_by_section.csv',
        'shipping_tags_by_date': 'voice_shipping_tags_by_date.csv',
        'remaining_summary': 'voice_remaining_summary.csv',
        'order_drop_by_section': 'voice_order_drop_by_section.csv',
        'da_picked_by_hour': 'voice_da_picked_hourly.csv',
        'da_picked_total': 'voice_da_picked_total.csv',
        'da_picked_detailed': 'voice_da_picked_detailed.csv',
        'da_remaining_summary': 'voice_da_remaining_summary.csv',
        'da_remaining_detailed': 'voice_da_remaining_detailed.csv'
    }
    
    # Load each file if it exists
    for key, filename in files.items():
        if os.path.exists(filename):
            try:
                data[key] = pd.read_csv(filename)
                
                # Convert date columns
                if key == 'hourly_breakdown' and 'date' in data[key].columns:
                    data[key]['date'] = pd.to_datetime(data[key]['date'])
                elif key == 'daily_totals' and 'date' in data[key].columns:
                    data[key]['date'] = pd.to_datetime(data[key]['date'])
                elif key == 'shipping_tags_by_date' and 'create_date' in data[key].columns:
                    data[key]['create_date'] = pd.to_datetime(data[key]['create_date'])
                elif key == 'remaining_summary' and 'create_date' in data[key].columns:
                    data[key]['create_date'] = pd.to_datetime(data[key]['create_date'])
                elif key == 'picked_raw' and 'operation_ts' in data[key].columns:
                    data[key]['operation_ts'] = pd.to_datetime(data[key]['operation_ts'])
                elif key == 'remaining_raw' and 'create_ts' in data[key].columns:
                    data[key]['create_ts'] = pd.to_datetime(data[key]['create_ts'])
                elif key == 'da_picked_detailed' and 'operation_ts' in data[key].columns:
                    data[key]['operation_ts'] = pd.to_datetime(data[key]['operation_ts'])
                elif key == 'da_remaining_detailed' and 'dt_rcvd' in data[key].columns:
                    data[key]['dt_rcvd'] = pd.to_datetime(data[key]['dt_rcvd'])
                    
            except Exception as e:
                st.error(f"Error loading {filename}: {e}")
                data[key] = pd.DataFrame()  # Empty dataframe as fallback
        else:
            data[key] = pd.DataFrame()  # Empty dataframe if file doesn't exist
    
    return data


def create_detailed_data_table(data):
    """Create detailed data table combining picked, remaining, and order drop data including DA"""
    detailed_data = []
    
    # Add picked data
    if not data['picked_by_section'].empty:
        picked_data = data['picked_by_section'].copy()
        picked_data['Type'] = 'Picked'
        picked_data = picked_data.rename(columns={'picked_unit_qty': 'Quantity'})
        detailed_data.append(picked_data[['section_desc', 'Type', 'Quantity']])
    
    # Add DA picked data
    if not data['da_picked_total'].empty:
        da_picked_total = data['da_picked_total']['total_pick_qty'].sum()
        da_picked_row = pd.DataFrame([{
            'section_desc': 'DA',
            'Type': 'Picked',
            'Quantity': da_picked_total
        }])
        detailed_data.append(da_picked_row)
    
    # Add remaining data
    if not data['remaining_by_section'].empty:
        remaining_data = data['remaining_by_section'].copy()
        remaining_data['Type'] = 'Remaining'
        remaining_data = remaining_data.rename(columns={'cases': 'Quantity'})
        detailed_data.append(remaining_data[['section_desc', 'Type', 'Quantity']])
    
    # Add DA remaining data
    if not data['da_remaining_summary'].empty:
        da_remaining_total = data['da_remaining_summary']['total_remaining_qty'].sum()
        da_remaining_row = pd.DataFrame([{
            'section_desc': 'DA',
            'Type': 'Remaining',
            'Quantity': da_remaining_total
        }])
        detailed_data.append(da_remaining_row)
    
    if detailed_data:
        combined_df = pd.concat(detailed_data, ignore_index=True)
        
        # Create pivot table for better display
        pivot_df = combined_df.pivot_table(
            values='Quantity',
            index='section_desc',
            columns='Type',
            aggfunc='sum',
            fill_value=0
        ).reset_index()
        
        # Add order drop data as a column
        if not data['order_drop_by_section'].empty:
            order_drop_data = data['order_drop_by_section'].copy()
            pivot_df = pd.merge(pivot_df, order_drop_data, on='section_desc', how='left')
            pivot_df = pivot_df.rename(columns={'pre_alloc': 'Order_Drop'})
            pivot_df['Order_Drop'] = pivot_df['Order_Drop'].fillna(0)
        
        # Add calculated columns
        if 'Picked' in pivot_df.columns and 'Remaining' in pivot_df.columns:
            pivot_df['Total'] = pivot_df['Picked'] + pivot_df['Remaining']
            pivot_df['Completion_Percentage'] = ((pivot_df['Picked'] / pivot_df['Total']) * 100).round(1)
        
        # Rename columns for display
        pivot_df = pivot_df.rename(columns={'section_desc': 'Section'})
        
        return pivot_df
    
    return pd.DataFrame()


def create_hourly_breakdown_table(data):
    """Create hourly breakdown table from Voice data - transposed with hours as rows, including DA"""
    if data['hourly_breakdown'].empty and data['da_picked_by_hour'].empty:
        return pd.DataFrame()
    
    # Create pivot table for hourly data (sections as index, hours as columns)
    if not data['hourly_breakdown'].empty:
        hourly_pivot = data['hourly_breakdown'].pivot_table(
            values='picked_unit_qty',
            index='section_desc',
            columns='hour',
            aggfunc='sum',
            fill_value=0
        )
    else:
        hourly_pivot = pd.DataFrame()
    
    # Add DA data as a new section
    if not data['da_picked_by_hour'].empty:
        print(f"DEBUG: DA picked by hour data found with {len(data['da_picked_by_hour'])} records")
        da_hourly = data['da_picked_by_hour'].copy()
        print(f"DEBUG: DA hourly columns: {da_hourly.columns.tolist()}")
        print(f"DEBUG: DA hourly sample data:\n{da_hourly.head()}")
        
        # If the file has date column, group by hour to aggregate across dates
        if 'date' in da_hourly.columns:
            print("DEBUG: Aggregating DA data across dates")
            da_hourly = da_hourly.groupby('hour')['pick_qty'].sum().reset_index()
        
        # Create a series for DA with hour as index
        da_series = da_hourly.set_index('hour')['pick_qty']
        print(f"DEBUG: DA series created with {len(da_series)} hours")
        
        # If hourly_pivot is empty, create it with DA only
        if hourly_pivot.empty:
            print("DEBUG: Creating new hourly_pivot with DA only")
            # Create DataFrame with hours as index, DA as column
            hourly_pivot = pd.DataFrame(index=da_series.index)
            hourly_pivot['DA'] = da_series
            hourly_pivot = hourly_pivot.T  # Transpose so DA becomes a row (section)
        else:
            print(f"DEBUG: Adding DA to existing hourly_pivot with shape {hourly_pivot.shape}")
            print(f"DEBUG: Existing sections: {hourly_pivot.index.tolist()}")
            # Add DA as a new row (which will become a column after transpose)
            # Initialize with zeros for all hours
            for hour in hourly_pivot.columns:
                if hour not in hourly_pivot.loc['DA'] if 'DA' in hourly_pivot.index else []:
                    if 'DA' not in hourly_pivot.index:
                        hourly_pivot.loc['DA'] = 0
                    
            # Now populate with actual values
            for hour, qty in da_series.items():
                if hour in hourly_pivot.columns:
                    hourly_pivot.loc['DA', hour] = qty
                else:
                    # Add missing hour column
                    hourly_pivot[hour] = 0
                    hourly_pivot.loc['DA', hour] = qty
            
            print(f"DEBUG: After adding DA, hourly_pivot shape: {hourly_pivot.shape}")
            print(f"DEBUG: Sections after DA: {hourly_pivot.index.tolist()}")
    else:
        print("DEBUG: No DA picked by hour data found")
    
    if hourly_pivot.empty:
        return pd.DataFrame()
    
    # Get current hour to filter out future hours
    from datetime import datetime
    current_hour = datetime.now().hour
    print(f"DEBUG: Current hour is {current_hour}, filtering to show hours 0-{current_hour}")
    
    # Only add hour columns up to current hour (0 to current_hour inclusive)
    for hour in range(current_hour + 1):
        if hour not in hourly_pivot.columns:
            hourly_pivot[hour] = 0
    
    # Sort columns (hours) in order and filter to only show past/current hours
    hour_cols = sorted([col for col in hourly_pivot.columns if isinstance(col, (int, float)) and col <= current_hour])
    hourly_pivot = hourly_pivot[hour_cols]
    
    # Transpose so hours become rows and sections become columns
    hourly_transposed = hourly_pivot.T
    
    print(f"DEBUG: After transpose, columns: {hourly_transposed.columns.tolist()}")
    print(f"DEBUG: Showing hours: {hourly_transposed.index.tolist()}")
    
    # Add Total column (sum across all sections for each hour)
    hourly_transposed['Total'] = hourly_transposed.sum(axis=1)
    
    # Sort by hour in descending order
    hourly_transposed = hourly_transposed.sort_index(ascending=False)
    
    # Reset index to make hour a column
    hourly_transposed = hourly_transposed.reset_index()
    hourly_transposed = hourly_transposed.rename(columns={'index': 'Hour'})
    
    return hourly_transposed


def load_background_css():
    """Load background image CSS"""
    try:
        if os.path.exists('background_css.txt'):
            with open('background_css.txt', 'r') as f:
                return f.read()
    except:
        pass
    return ""

def create_voice_completion_gauge(data):
    """Create gauge/dial chart showing overall completion percentage for Voice system"""
    try:
        # Calculate overall completion from picked and remaining data
        total_picked = 0
        total_remaining = 0
        
        # Debug: Print available data keys
        print(f"Available data keys: {list(data.keys())}")
        
        if 'picked_by_section' in data and not data['picked_by_section'].empty:
            total_picked = float(data['picked_by_section']['picked_unit_qty'].sum())
            print(f"Total picked: {total_picked}")
        else:
            print("No picked_by_section data available")
        
        # Add DA picked to total
        if 'da_picked_total' in data and not data['da_picked_total'].empty:
            da_picked = float(data['da_picked_total']['total_pick_qty'].sum())
            total_picked += da_picked
            print(f"DA picked: {da_picked}, New total picked: {total_picked}")
        
        if 'remaining_by_section' in data and not data['remaining_by_section'].empty:
            total_remaining = float(data['remaining_by_section']['cases'].sum())
            print(f"Total remaining: {total_remaining}")
        else:
            print("No remaining_by_section data available")
        
        # Add DA remaining to total
        if 'da_remaining_summary' in data and not data['da_remaining_summary'].empty:
            da_remaining = float(data['da_remaining_summary']['total_remaining_qty'].sum())
            total_remaining += da_remaining
            print(f"DA remaining: {da_remaining}, New total remaining: {total_remaining}")
        
        total_cases = total_picked + total_remaining
        print(f"Total cases: {total_cases}")
        
        if total_cases == 0:
            overall_percentage = 0
        else:
            overall_percentage = (total_picked / total_cases) * 100
            
        print(f"Overall completion percentage: {overall_percentage:.1f}%")
        
        # Determine color based on completion percentage
        if overall_percentage < 50:
            gauge_color = "#FF4444"  # Red
        elif overall_percentage < 80:
            gauge_color = "#FFA500"  # Orange
        else:
            gauge_color = "#4CAF50"  # Green
        
        fig = go.Figure(go.Indicator(
            mode = "gauge+number",
            value = overall_percentage,
            number = {'suffix': "%", 'font': {'size': 36, 'color': 'white'}},
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "<b style='font-size:1.4em;'>Overall Completion</b>", 'font': {'size': 24, 'color': 'white'}},
            gauge = {
                'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "white", 'tickfont': {'size': 10, 'color': 'white'}},
                'bar': {'color': gauge_color, 'thickness': 0.3},
                'bgcolor': "#050541",
                'borderwidth': 2,
                'bordercolor': "white",
                'steps': [
                    {'range': [0, 50], 'color': 'rgba(255, 68, 68, 0.2)'},
                    {'range': [50, 80], 'color': 'rgba(255, 165, 0, 0.2)'},
                    {'range': [80, 100], 'color': 'rgba(76, 175, 80, 0.2)'}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 90
                }
            }
        ))
        
        fig.update_layout(
            paper_bgcolor = "#050541",
            plot_bgcolor = "#050541",
            font = {'color': "white", 'family': "Arial"},
            height=400,
            margin=dict(l=20, r=20, t=60, b=20)
        )
        
        return fig
    
    except Exception as e:
        print(f"Error creating completion gauge: {e}")
        # Return a default gauge showing 0% if there's an error
        fig = go.Figure(go.Indicator(
            mode = "gauge+number",
            value = 0,
            number = {'suffix': "%", 'font': {'size': 36, 'color': 'white'}},
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "<b style='font-size:1.4em;'>Overall Completion</b>", 'font': {'size': 24, 'color': 'white'}},
            gauge = {
                'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "white", 'tickfont': {'size': 10, 'color': 'white'}},
                'bar': {'color': "#FF4444", 'thickness': 0.3},
                'bgcolor': "#050541",
                'borderwidth': 2,
                'bordercolor': "white",
                'steps': [
                    {'range': [0, 50], 'color': 'rgba(255, 68, 68, 0.2)'},
                    {'range': [50, 80], 'color': 'rgba(255, 165, 0, 0.2)'},
                    {'range': [80, 100], 'color': 'rgba(76, 175, 80, 0.2)'}
                ]
            }
        ))
        
        fig.update_layout(
            paper_bgcolor = "#050541",
            plot_bgcolor = "#050541",
            font = {'color': "white", 'family': "Arial"},
            height=400,
            margin=dict(l=20, r=20, t=60, b=20)
        )
        
        return fig


def create_label_dates_table(data):
    """Create label dates table showing shipping tag count per date"""
    if data['shipping_tags_by_date'].empty:
        return pd.DataFrame()
    
    # Simple table with just date and count
    labels_df = data['shipping_tags_by_date'].copy()
    labels_df = labels_df.rename(columns={
        'create_date': 'Date',
        'shipping_tag_count': 'Labels'
    })
    
    # Format date column if it's datetime
    if pd.api.types.is_datetime64_any_dtype(labels_df['Date']):
        labels_df['Date'] = labels_df['Date'].dt.strftime('%Y-%m-%d')
    
    # Sort by date
    labels_df = labels_df.sort_values('Date')
    
    return labels_df


def create_da_remaining_summary_table(data):
    """Create DA remaining summary table showing date, labels count, and cases sum"""
    if data['da_remaining_detailed'].empty:
        return pd.DataFrame()
    
    # Get the detailed DA remaining data
    da_df = data['da_remaining_detailed'].copy()
    
    # Format date column if it's datetime
    if 'dt_rcvd' in da_df.columns:
        if pd.api.types.is_datetime64_any_dtype(da_df['dt_rcvd']):
            da_df['dt_rcvd'] = da_df['dt_rcvd'].dt.date
        
        # Group by date to get count of labels and sum of cases
        summary_df = da_df.groupby('dt_rcvd').agg({
            'rcv_unit_tag_id': 'count',  # Count of labels
            'rcv_qty': 'sum'  # Sum of cases (rcv_qty)
        }).reset_index()
        
        # Rename columns
        summary_df.columns = ['Date', 'Labels', 'Cases']
        
        # Format date to string
        summary_df['Date'] = pd.to_datetime(summary_df['Date']).dt.strftime('%Y-%m-%d')
        
        # Sort by date
        summary_df = summary_df.sort_values('Date')
        
        return summary_df
    
    return pd.DataFrame()


def create_section_performance_chart(data):
    """Create horizontal bar chart showing picked vs remaining cases by section, including DA"""
    if data['picked_by_section'].empty or data['remaining_by_section'].empty:
        return None
    
    # Merge picked and remaining data
    picked_df = data['picked_by_section'].rename(columns={'picked_unit_qty': 'Picked'})
    remaining_df = data['remaining_by_section'].rename(columns={'cases': 'Remaining'})
    
    merged_df = pd.merge(picked_df, remaining_df, on='section_desc', how='outer').fillna(0)
    
    # Add DA data as a section
    if not data['da_picked_total'].empty and not data['da_remaining_summary'].empty:
        da_picked_total = data['da_picked_total']['total_pick_qty'].sum()
        da_remaining_total = data['da_remaining_summary']['total_remaining_qty'].sum()
        
        da_row = pd.DataFrame([{
            'section_desc': 'DA',
            'Picked': da_picked_total,
            'Remaining': da_remaining_total
        }])
        
        merged_df = pd.concat([merged_df, da_row], ignore_index=True)
    elif not data['da_picked_total'].empty:
        # Only picked data available for DA
        da_picked_total = data['da_picked_total']['total_pick_qty'].sum()
        da_row = pd.DataFrame([{
            'section_desc': 'DA',
            'Picked': da_picked_total,
            'Remaining': 0
        }])
        merged_df = pd.concat([merged_df, da_row], ignore_index=True)
    elif not data['da_remaining_summary'].empty:
        # Only remaining data available for DA
        da_remaining_total = data['da_remaining_summary']['total_remaining_qty'].sum()
        da_row = pd.DataFrame([{
            'section_desc': 'DA',
            'Picked': 0,
            'Remaining': da_remaining_total
        }])
        merged_df = pd.concat([merged_df, da_row], ignore_index=True)
    
    # Clean section_desc to ensure proper alignment
    merged_df['section_desc'] = merged_df['section_desc'].astype(str).str.strip()
    
    # Reset index to ensure clean dataframe
    merged_df = merged_df.reset_index(drop=True)
    
    merged_df = merged_df.sort_values('Picked', ascending=True)
    
    fig = go.Figure()
    
    # Add picked cases
    fig.add_trace(go.Bar(
        y=merged_df['section_desc'],
        x=merged_df['Picked'],
        name='Picked',
        orientation='h',
        marker_color='#4CAF50',  # Green
        text=merged_df['Picked'].round(1),
        textposition='inside'
    ))
    
    # Add remaining cases
    fig.add_trace(go.Bar(
        y=merged_df['section_desc'],
        x=merged_df['Remaining'],
        name='Remaining',
        orientation='h',
        marker_color='#FF6B6B',  # Light Red
        text=merged_df['Remaining'].round(1),
        textposition='inside'
    ))
    
    fig.update_layout(
        title='Cases Picked vs Remaining by Section',
        xaxis_title='Number of Cases',
        yaxis_title='Section',
        yaxis=dict(
            automargin=True,
            tickmode='array',
            tickvals=list(range(len(merged_df))),
            ticktext=merged_df['section_desc'].tolist(),
            side='left',
            tickfont=dict(size=12),
            type='category'
        ),
        barmode='stack',
        height=600,
        showlegend=True,
        font=dict(size=12),
        margin=dict(l=100, r=20, t=60, b=60)
    )
    
    return fig


def create_completion_percentage_chart(data):
    """Create horizontal bar chart showing completion percentage by section"""
    if data['picked_by_section'].empty or data['remaining_by_section'].empty:
        return None
    
    # Merge and calculate percentages
    picked_df = data['picked_by_section'].rename(columns={'picked_unit_qty': 'Picked'})
    remaining_df = data['remaining_by_section'].rename(columns={'cases': 'Remaining'})
    
    merged_df = pd.merge(picked_df, remaining_df, on='section_desc', how='outer').fillna(0)
    merged_df['Total'] = merged_df['Picked'] + merged_df['Remaining']
    merged_df['Completion_Percentage'] = ((merged_df['Picked'] / merged_df['Total']) * 100).round(1)
    merged_df = merged_df.sort_values('Completion_Percentage', ascending=True)
    
    # Color code based on completion percentage
    colors = ['#FF4444' if x < 50 else '#FFA500' if x < 80 else '#4CAF50' 
             for x in merged_df['Completion_Percentage']]
    
    fig = go.Figure([
        go.Bar(
            y=merged_df['section_desc'],
            x=merged_df['Completion_Percentage'],
            orientation='h',
            marker_color=colors,
            text=[f"{x:.1f}%" for x in merged_df['Completion_Percentage']],
            textposition='inside'
        )
    ])
    
    fig.update_layout(
        title='Completion Percentage by Section',
        xaxis_title='Completion Percentage (%)',
        yaxis_title='Section',
        height=600,
        showlegend=False
    )
    
    # Add reference lines
    fig.add_vline(x=50, line_dash="dash", line_color="red", annotation_text="50%")
    fig.add_vline(x=80, line_dash="dash", line_color="orange", annotation_text="80%")
    fig.add_vline(x=95, line_dash="dash", line_color="green", annotation_text="95%")
    
    return fig


def main():
    """Main dashboard function"""
    
    # Enhanced styling to match original - optimized for space
    st.markdown("""
    <style>
    /* Hide Streamlit header, menu, and footer */
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    
    /* Optimize overall layout spacing - minimal padding */
    .main .block-container {
        padding-top: 0.2rem !important;
        padding-bottom: 0.2rem !important;
        max-width: none;
    }
    
    /* Remove extra spacing from top */
    .main > div:first-child {
        padding-top: 0 !important;
    }
    
    /* Reduce tab spacing */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        padding-top: 0.2rem;
    }
    
    /* Basic table styling */
    .stDataFrame {
        width: 100%;
    }
    
    /* Enhanced table text styling */
    .stDataFrame table th,
    .stDataFrame table td {
        text-align: center !important;
        font-weight: bold !important;
        color: #1a1a1a !important;
        font-size: 14px !important;
    }
    
    .stDataFrame table th {
        background-color: #f5f5f5 !important;
        font-size: 15px !important;
    }
    
    /* Enhanced metric box styling */
    [data-testid="metric-container"] {
        background-color: #f8f9fa !important;
        border: 2px solid #007bff !important;
        border-radius: 10px !important;
        padding: 1rem !important;
        box-shadow: 0 4px 8px rgba(0,123,255,0.2) !important;
        margin: 5px 0 !important;
    }
    
    /* Metric value styling */
    [data-testid="metric-value"] {
        font-size: 2rem !important;
        font-weight: bold !important;
        color: #007bff !important;
    }
    
    /* Metric label styling */
    [data-testid="metric-label"] {
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        color: #495057 !important;
    }
    
    /* Main container optimizations */
    .main .block-container {
        max-width: 100% !important;
        padding-left: 0.5rem !important;
        padding-right: 0.5rem !important;
        background-color: rgba(255, 255, 255, 0.98);
        border-radius: 10px;
        backdrop-filter: blur(3px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    
    /* Section heading styling */
    .section-header {
        background: linear-gradient(135deg, #007bff, #0056b3);
        color: white;
        padding: 15px 20px;
        border-radius: 10px;
        margin: 10px 0 20px 0;
        font-size: 1.3rem;
        font-weight: bold;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        box-shadow: 0 4px 8px rgba(0,123,255,0.3);
        border: 2px solid rgba(255, 255, 255, 0.2);
        backdrop-filter: blur(4px);
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Load and apply background image CSS
    background_css = load_background_css()
    if background_css:
        st.markdown(f"""
        <style>
        {background_css}
        </style>
        """, unsafe_allow_html=True)
    
    # Get last updated time from CSV files
    last_updated = "Never"
    try:
        voice_picked_file = 'voice_picked_results.csv'
        voice_remaining_file = 'voice_remaining_results.csv'
        
        if os.path.exists(voice_picked_file):
            mod_time = os.path.getmtime(voice_picked_file)
            last_updated = datetime.fromtimestamp(mod_time).strftime('%Y-%m-%d %H:%M:%S')
        elif os.path.exists(voice_remaining_file):
            mod_time = os.path.getmtime(voice_remaining_file)
            last_updated = datetime.fromtimestamp(mod_time).strftime('%Y-%m-%d %H:%M:%S')
    except:
        pass
    
    
    # Compact Header with Timestamp in Box - minimal spacing
    st.markdown(f"""
    <div style="margin-top: -50px; margin-bottom: -30px;">
        <div style="text-align: right; margin-bottom: 2px;">
            <div style="
                display: inline-block;
                background-color: rgba(248, 249, 250, 0.98);
                border: 2px solid #007bff;
                border-radius: 6px;
                padding: 0.3rem 0.6rem;
                box-shadow: 0 4px 8px rgba(0,123,255,0.4);
                text-align: center;
                backdrop-filter: blur(4px);
            ">
                <span style="color: #495057; font-size: 0.75rem; font-weight: 600;">Last Updated: </span>
                <span style="color: #007bff; font-size: 0.85rem; font-weight: bold;">{last_updated}</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Simple Header - "VOICE DEPARTMENT" aligned with Last Updated box - minimal spacing
    st.markdown("""
    <div style="margin-top: -50px; margin-bottom: -25px;">
        <div style="text-align: left; margin-bottom: 2px;">
            <div style="
                display: inline-block;
                background: linear-gradient(90deg, #007bff 0%, #0056b3 100%);
                padding: 6px 12px;
                border-radius: 6px;
                box-shadow: 0 4px 8px rgba(0,123,255,0.4);
                border: 2px solid rgba(255, 255, 255, 0.2);
                backdrop-filter: blur(4px);
                margin-left: 15px;
            ">
                <h1 style="
                    color: white;
                    margin: 0;
                    font-size: 1.2rem;
                    font-weight: bold;
                    text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
                ">VOICE DEPARTMENT</h1>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    
    # Load data
    data = load_data()
    
    # Create simplified tabs  
    tab1, tab2 = st.tabs(["📋 Detail Data", "📊 Analytics"])
    
    # Tab 1: Detail Data - New Layout (matching CASEPACK system)
    with tab1:
        # 2-column layout: Left (Gauge + Metrics), Right (Tables)
        left_col, right_col = st.columns([1, 2])
        
        with left_col:
            # Calculate separate metrics for SSTK and DA
            sstk_picked = data['picked_by_section']['picked_unit_qty'].sum() if not data['picked_by_section'].empty else 0
            sstk_remaining = data['remaining_by_section']['cases'].sum() if not data['remaining_by_section'].empty else 0
            total_order_drop = data['order_drop_by_section']['pre_alloc'].sum() if not data['order_drop_by_section'].empty else 0
            
            da_picked = data['da_picked_total']['total_pick_qty'].sum() if not data['da_picked_total'].empty else 0
            da_remaining = data['da_remaining_summary']['total_remaining_qty'].sum() if not data['da_remaining_summary'].empty else 0
            
            # Calculate completion percentages
            sstk_completion = ((sstk_picked / (sstk_picked + sstk_remaining)) * 100) if (sstk_picked + sstk_remaining) > 0 else 0
            da_completion = ((da_picked / (da_picked + da_remaining)) * 100) if (da_picked + da_remaining) > 0 else 0
            
            # SSTK Completion Bar
            sstk_color = "#4CAF50" if sstk_completion >= 80 else "#FFA500" if sstk_completion >= 50 else "#FF4444"
            st.markdown(f"""
            <div style="
                background-color: #050541;
                border: 2px solid #007bff;
                border-radius: 8px;
                padding: 0.6rem;
                margin: 5px 0;
                box-shadow: 0 4px 8px rgba(0,123,255,0.3);
            ">
                <p style="color: #ffffff; font-size: 1.1rem; font-weight: bold; margin: 0 0 8px 0; text-align: center;">SSTK COMPLETION</p>
                <div style="background-color: #1a1a2e; border-radius: 10px; height: 40px; position: relative; overflow: hidden;">
                    <div style="
                        background: linear-gradient(90deg, {sstk_color}, {sstk_color}aa);
                        width: {sstk_completion}%;
                        height: 100%;
                        border-radius: 10px;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        transition: width 0.5s ease;
                    ">
                        <span style="color: white; font-weight: bold; font-size: 1.2rem; position: absolute; width: 100%; text-align: center;">
                            {sstk_completion:.1f}%
                        </span>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # DA Completion Bar
            da_color = "#6f42c1" if da_completion >= 80 else "#9b59b6" if da_completion >= 50 else "#8e44ad"
            st.markdown(f"""
            <div style="
                background-color: #050541;
                border: 2px solid #6f42c1;
                border-radius: 8px;
                padding: 0.6rem;
                margin: 5px 0;
                box-shadow: 0 4px 8px rgba(111,66,193,0.3);
            ">
                <p style="color: #ffffff; font-size: 1.1rem; font-weight: bold; margin: 0 0 8px 0; text-align: center;">DA COMPLETION</p>
                <div style="background-color: #1a1a2e; border-radius: 10px; height: 40px; position: relative; overflow: hidden;">
                    <div style="
                        background: linear-gradient(90deg, {da_color}, {da_color}aa);
                        width: {da_completion}%;
                        height: 100%;
                        border-radius: 10px;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        transition: width 0.5s ease;
                    ">
                        <span style="color: white; font-weight: bold; font-size: 1.2rem; position: absolute; width: 100%; text-align: center;">
                            {da_completion:.1f}%
                        </span>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            
            # Key Metrics - Split into SSTK and DA columns
            metric_col1, metric_col2 = st.columns(2)
            
            with metric_col1:
                # SSTK Key Metrics heading
                st.markdown("""
                <div style="
                    background: linear-gradient(135deg, #007bff, #0056b3);
                    color: white;
                    padding: 6px 8px;
                    border-radius: 5px;
                    margin: 3px 0 5px 0;
                    font-size: 0.95rem;
                    font-weight: bold;
                    text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
                    text-align: center;
                ">
                    SSTK METRICS
                </div>
                """, unsafe_allow_html=True)
                
                # SSTK Picked
                st.markdown(f"""
                <div style="
                    background-color: #050541;
                    border: 2px solid #007bff;
                    border-radius: 6px;
                    padding: 0.4rem;
                    text-align: center;
                    margin: 3px 0;
                ">
                    <h4 style="color: #ffffff; font-size: 1.4rem; font-weight: bold; margin: 0;">{sstk_picked:,.0f}</h4>
                    <p style="color: #ffffff; font-size: 0.75rem; font-weight: 600; margin: 0;">Picked</p>
                </div>
                """, unsafe_allow_html=True)
                
                # SSTK Remaining
                st.markdown(f"""
                <div style="
                    background-color: #050541;
                    border: 2px solid #007bff;
                    border-radius: 6px;
                    padding: 0.4rem;
                    text-align: center;
                    margin: 3px 0;
                ">
                    <h4 style="color: #ffffff; font-size: 1.4rem; font-weight: bold; margin: 0;">{sstk_remaining:,.0f}</h4>
                    <p style="color: #ffffff; font-size: 0.75rem; font-weight: 600; margin: 0;">Remaining</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Order Drop
                st.markdown(f"""
                <div style="
                    background-color: #050541;
                    border: 2px solid #007bff;
                    border-radius: 6px;
                    padding: 0.4rem;
                    text-align: center;
                    margin: 3px 0;
                ">
                    <h4 style="color: #ffffff; font-size: 1.4rem; font-weight: bold; margin: 0;">{total_order_drop:,.0f}</h4>
                    <p style="color: #ffffff; font-size: 0.75rem; font-weight: 600; margin: 0;">Order Drop</p>
                </div>
                """, unsafe_allow_html=True)
            
            with metric_col2:
                # DA Key Metrics heading
                st.markdown("""
                <div style="
                    background: linear-gradient(135deg, #6f42c1, #563d7c);
                    color: white;
                    padding: 6px 8px;
                    border-radius: 5px;
                    margin: 3px 0 5px 0;
                    font-size: 0.95rem;
                    font-weight: bold;
                    text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
                    text-align: center;
                ">
                    DA METRICS
                </div>
                """, unsafe_allow_html=True)
                
                # DA Picked
                st.markdown(f"""
                <div style="
                    background-color: #050541;
                    border: 2px solid #6f42c1;
                    border-radius: 6px;
                    padding: 0.4rem;
                    text-align: center;
                    margin: 3px 0;
                ">
                    <h4 style="color: #ffffff; font-size: 1.4rem; font-weight: bold; margin: 0;">{da_picked:,.0f}</h4>
                    <p style="color: #ffffff; font-size: 0.75rem; font-weight: 600; margin: 0;">Picked</p>
                </div>
                """, unsafe_allow_html=True)
                
                # DA Remaining
                st.markdown(f"""
                <div style="
                    background-color: #050541;
                    border: 2px solid #6f42c1;
                    border-radius: 6px;
                    padding: 0.4rem;
                    text-align: center;
                    margin: 3px 0;
                ">
                    <h4 style="color: #ffffff; font-size: 1.4rem; font-weight: bold; margin: 0;">{da_remaining:,.0f}</h4>
                    <p style="color: #ffffff; font-size: 0.75rem; font-weight: 600; margin: 0;">Remaining</p>
                </div>
                """, unsafe_allow_html=True)
            
            # Minimal spacing for alignment
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
        
        with right_col:
            # Detailed Data Table (condensed, no heading)
            detailed_data = create_detailed_data_table(data)
            if not detailed_data.empty:
                display_df = detailed_data.copy()
                numeric_cols = display_df.select_dtypes(include=[np.number]).columns
                for col in numeric_cols:
                    if 'Percentage' in col:
                        display_df[col] = display_df[col].round(1).astype(str) + '%'
                    else:
                        display_df[col] = display_df[col].round(0).astype(int)
                
                # Display table with reduced height
                st.dataframe(
                    display_df, 
                    use_container_width=True, 
                    hide_index=True,
                    height=250
                )
            else:
                st.warning("⚠️ Could not load detailed data.")
            
            # Hourly Data Table - wrapped in column layout to control width
            hourly_data = create_hourly_breakdown_table(data)
            if not hourly_data.empty:
                # Use a column with limited width for the table and header
                col_hourly, col_spacer_hourly = st.columns([0.6, 0.4])
                with col_hourly:
                    # Small header for Hourly Data - minimal spacing
                    st.markdown("""
                    <div style="
                        background: linear-gradient(135deg, #28a745, #1e7e34);
                        color: white;
                        padding: 3px 8px;
                        border-radius: 4px;
                        margin: 3px 0 3px 0;
                        font-size: 0.8rem;
                        font-weight: bold;
                        text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
                        box-shadow: 0 2px 4px rgba(40,167,69,0.3);
                    ">
                        HOUR BY HOUR VIEW
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Configure columns with narrow width
                    column_config = {
                        "Hour": st.column_config.NumberColumn("Hour", width=50)
                    }
                    # Add config for each section column to make them narrow
                    for col in hourly_data.columns:
                        if col != "Hour":
                            column_config[col] = st.column_config.NumberColumn(col, width=65)
                    
                    st.dataframe(
                        hourly_data,
                        use_container_width=True,
                        hide_index=True,
                        height=280,
                        column_config=column_config
                    )
            else:
                st.warning("⚠️ Could not load hourly breakdown data.")
            
            # Label Dates and DA Remaining Summary Tables - side by side
            label_dates_data = create_label_dates_table(data)
            da_remaining_summary_data = create_da_remaining_summary_table(data)
            
            # Create two columns for the tables
            col_label, col_da_remaining, col_spacer = st.columns([0.20, 0.25, 0.55])
            
            with col_label:
                # Small header for Label Dates - minimal spacing
                st.markdown("""
                <div style="
                    background: linear-gradient(135deg, #fd7e14, #e55100);
                    color: white;
                    padding: 5px 10px;
                    border-radius: 5px;
                    margin: 3px 0 5px 0;
                    font-size: 0.9rem;
                    font-weight: bold;
                    text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
                    box-shadow: 0 2px 4px rgba(253,126,20,0.3);
                ">
                    SSTK PICK DATES
                </div>
                """, unsafe_allow_html=True)
                
                # Interactive date buttons only (no table)
                if not label_dates_data.empty:
                    for idx, row in label_dates_data.iterrows():
                        date_str = row['Date']
                        if st.button(f"📋 {date_str} ({int(row['Labels'])} labels)", key=f"label_date_{date_str}", use_container_width=True):
                            # Store selected date in session state
                            st.session_state['selected_label_date'] = date_str
                            st.rerun()
                else:
                    st.warning("⚠️ No label dates data")
            
            # Show details if a date is selected
            if 'selected_label_date' in st.session_state and st.session_state['selected_label_date']:
                selected_date = st.session_state['selected_label_date']
                
                # Filter remaining results by selected date
                if not data['remaining_raw'].empty:
                    remaining_df = data['remaining_raw'].copy()
                    
                    # Convert create_ts to date for filtering
                    if 'create_ts' in remaining_df.columns:
                        remaining_df['create_date_str'] = pd.to_datetime(remaining_df['create_ts']).dt.strftime('%Y-%m-%d')
                        
                        # Filter by selected date
                        filtered_df = remaining_df[remaining_df['create_date_str'] == selected_date].copy()
                        
                        if not filtered_df.empty:
                            st.markdown("---")
                            
                            # Header with close button
                            col_header, col_close = st.columns([0.8, 0.2])
                            with col_header:
                                st.markdown(f"""
                                <div style="
                                    background: linear-gradient(135deg, #fd7e14, #e55100);
                                    color: white;
                                    padding: 8px 12px;
                                    border-radius: 5px;
                                    margin: 5px 0;
                                    font-size: 1rem;
                                    font-weight: bold;
                                ">
                                    📋 LABEL DETAILS FOR {selected_date} ({len(filtered_df)} records)
                                </div>
                                """, unsafe_allow_html=True)
                            
                            with col_close:
                                if st.button("✖ Close", key="close_label_details"):
                                    st.session_state['selected_label_date'] = None
                                    st.rerun()
                            
                            # Select relevant columns to display
                            display_columns = []
                            for col in ['shipping_tag_id', 'dest_store_nbr', 'cases', 'section_desc', 'create_ts']:
                                if col in filtered_df.columns:
                                    display_columns.append(col)
                            
                            if display_columns:
                                display_df = filtered_df[display_columns].copy()
                                
                                # Format timestamps
                                if 'create_ts' in display_df.columns:
                                    display_df['create_ts'] = pd.to_datetime(display_df['create_ts']).dt.strftime('%Y-%m-%d %H:%M')
                                
                                # Rename columns for better display
                                column_rename = {
                                    'shipping_tag_id': 'Label ID',
                                    'dest_store_nbr': 'Store',
                                    'cases': 'Cases',
                                    'section_desc': 'Section',
                                    'create_ts': 'Created'
                                }
                                display_df = display_df.rename(columns={k: v for k, v in column_rename.items() if k in display_df.columns})
                                
                                # Display the table
                                st.dataframe(
                                    display_df,
                                    use_container_width=True,
                                    hide_index=True,
                                    height=300
                                )
                                
                                # Summary statistics
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.metric("Total Labels", len(filtered_df))
                                with col2:
                                    if 'Cases' in display_df.columns:
                                        st.metric("Total Cases", f"{display_df['Cases'].sum():,.0f}")
                                with col3:
                                    if 'Store' in display_df.columns:
                                        st.metric("Unique Stores", display_df['Store'].nunique())
                        else:
                            st.info(f"No detailed data found for {selected_date}")
                else:
                    st.warning("Detailed data not available")
            
            with col_da_remaining:
                # Small header for DA Remaining Summary - minimal spacing
                st.markdown("""
                <div style="
                    background: linear-gradient(135deg, #6f42c1, #563d7c);
                    color: white;
                    padding: 5px 10px;
                    border-radius: 5px;
                    margin: 3px 0 5px 0;
                    font-size: 0.9rem;
                    font-weight: bold;
                    text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
                    box-shadow: 0 2px 4px rgba(111,66,193,0.3);
                ">
                    DA UNPICKED LABELS
                </div>
                """, unsafe_allow_html=True)
                
                # Interactive date buttons only (no table)
                if not da_remaining_summary_data.empty:
                    for idx, row in da_remaining_summary_data.iterrows():
                        date_str = row['Date']
                        labels_count = int(row['Labels'])
                        cases_count = int(row['Cases'])
                        if st.button(f"📦 {date_str} ({labels_count} labels, {cases_count} cases)", key=f"da_date_{date_str}", use_container_width=True):
                            # Store selected date in session state
                            st.session_state['selected_da_date'] = date_str
                            st.rerun()
                else:
                    st.info("ℹ️ No DA data")
            
            # Show DA details if a date is selected
            if 'selected_da_date' in st.session_state and st.session_state['selected_da_date']:
                selected_date = st.session_state['selected_da_date']
                
                # Filter DA remaining detailed by selected date
                if not data['da_remaining_detailed'].empty:
                    da_df = data['da_remaining_detailed'].copy()
                    
                    # Convert dt_rcvd to date string for filtering
                    if 'dt_rcvd' in da_df.columns:
                        if pd.api.types.is_datetime64_any_dtype(da_df['dt_rcvd']):
                            da_df['dt_rcvd_str'] = da_df['dt_rcvd'].dt.strftime('%Y-%m-%d')
                        else:
                            da_df['dt_rcvd_str'] = pd.to_datetime(da_df['dt_rcvd']).dt.strftime('%Y-%m-%d')
                        
                        # Filter by selected date
                        filtered_df = da_df[da_df['dt_rcvd_str'] == selected_date].copy()
                        
                        if not filtered_df.empty:
                            st.markdown("---")
                            
                            # Header with close button
                            col_header, col_close = st.columns([0.8, 0.2])
                            with col_header:
                                st.markdown(f"""
                                <div style="
                                    background: linear-gradient(135deg, #6f42c1, #563d7c);
                                    color: white;
                                    padding: 8px 12px;
                                    border-radius: 5px;
                                    margin: 5px 0;
                                    font-size: 1rem;
                                    font-weight: bold;
                                ">
                                    📦 DA DETAILS FOR {selected_date} ({len(filtered_df)} records)
                                </div>
                                """, unsafe_allow_html=True)
                            
                            with col_close:
                                if st.button("✖ Close", key="close_da_details"):
                                    st.session_state['selected_da_date'] = None
                                    st.rerun()
                            
                            # Select relevant columns to display
                            display_columns = []
                            for col in ['rcv_unit_tag_id', 'item_nbr', 'item1_desc', 'rcv_qty', 'ship_qty', 'remaining_qty', 'assigned_slot_id', 'actual_slot_id', 'door']:
                                if col in filtered_df.columns:
                                    display_columns.append(col)
                            
                            if display_columns:
                                display_df = filtered_df[display_columns].copy()
                                
                                # Rename columns for better display
                                column_rename = {
                                    'rcv_unit_tag_id': 'Tag ID',
                                    'item_nbr': 'Item #',
                                    'item1_desc': 'Description',
                                    'rcv_qty': 'Rcv Qty',
                                    'ship_qty': 'Ship Qty',
                                    'remaining_qty': 'Remaining',
                                    'assigned_slot_id': 'Assigned Slot',
                                    'actual_slot_id': 'Actual Slot',
                                    'door': 'Door'
                                }
                                display_df = display_df.rename(columns={k: v for k, v in column_rename.items() if k in display_df.columns})
                                
                                # Display the table
                                st.dataframe(
                                    display_df,
                                    use_container_width=True,
                                    hide_index=True,
                                    height=300
                                )
                                
                                # Summary statistics
                                col1, col2, col3, col4 = st.columns(4)
                                with col1:
                                    st.metric("Total Tags", len(filtered_df))
                                with col2:
                                    if 'Rcv Qty' in display_df.columns:
                                        st.metric("Total Rcv Qty", f"{display_df['Rcv Qty'].sum():,.0f}")
                                with col3:
                                    if 'Ship Qty' in display_df.columns:
                                        st.metric("Total Ship Qty", f"{display_df['Ship Qty'].sum():,.0f}")
                                with col4:
                                    if 'Remaining' in display_df.columns:
                                        st.metric("Total Remaining", f"{display_df['Remaining'].sum():,.0f}")
                        else:
                            st.info(f"No detailed data found for {selected_date}")
                else:
                    st.warning("Detailed data not available")
    
    # Tab 2: Analytics (bigger chart, no title, extended height)
    with tab2:
        # Section Performance Chart - Full Width with Extended Height
        chart1 = create_section_performance_chart(data)
        if chart1:
            # Update the chart height to be much taller
            chart1.update_layout(height=800)  # Increased from default ~400 to 800
            st.plotly_chart(chart1, use_container_width=True)
        else:
            st.warning("Could not create section performance chart")


if __name__ == "__main__":
    main()

