"""
Main runner script for Voice Department Order Processing Dashboard with Tabbed Interface
This script:
1. Runs SQL queries to get fresh data from Voice picked and remaining queries
2. Processes the data with pivots and analytics
3. Launches the tabbed dashboard
4. Continuously refreshes every hour

Based on run_dashboard_tabs.py but customized for Voice Department Order Processing
"""

import subprocess
import time
import threading
import webbrowser
import psutil
import pyodbc
import pandas as pd
import os
from datetime import datetime
import sys


class VoiceOrderProcessingDashboardSystem:
    """Main system to orchestrate SQL execution, data processing, and tabbed dashboard launch"""
    
    def __init__(self):
        self.dashboard_process = None
        self.refresh_thread = None
        self.running = True
        self.refresh_method = 'kill_reopen'  # 'kill_reopen' or 'refresh_page'
        
        # Informix database connection parameters (matching run_dashboard.py)
        self.host = "dsinfmxro.s07101.ca.wal-mart.com"
        self.server = "dsinfmx"
        self.database = "dc_sys_common"
        self.username = "svcifmscra1"
        self.password = "VNQcBesgDNbMM7#P"
        self.port = "23300"
        
        # ODBC connection string
        self.connection_string = (
            f"DRIVER={{IBM INFORMIX ODBC DRIVER (64-bit)}};"
            f"SERVER={self.server};"
            f"HOST={self.host};"
            f"SERVICE={self.port};"
            f"DATABASE={self.database};"
            f"UID={self.username};"
            f"PWD={self.password};"
            f"PROTOCOL=onsoctcp;"
        )
    
    def run_sql_query(self, sql_file, output_file):
        """Execute a single SQL query and save to CSV"""
        print(f"  Executing: {sql_file} -> {output_file}")
        start_time = datetime.now()
        
        connection = None
        cursor = None
        
        try:
            # Check if SQL file exists
            if not os.path.exists(sql_file):
                raise FileNotFoundError(f"SQL file not found: {sql_file}")
            
            # Read SQL query
            with open(sql_file, 'r') as file:
                query = file.read()
            
            # Connect to database with optimized settings
            connection = pyodbc.connect(
                self.connection_string,
                timeout=30,  # 30 second connection timeout
                autocommit=True
            )
            cursor = connection.cursor()
            
            # Set query timeout
            cursor.execute("SET ISOLATION TO DIRTY READ")  # Informix optimization
            
            # Execute query and save to CSV with chunking for large results
            df = pd.read_sql(query, connection, chunksize=10000)
            
            # If chunked, combine chunks
            if hasattr(df, '__iter__'):
                combined_df = pd.concat(df, ignore_index=True)
            else:
                combined_df = df
            
            combined_df.to_csv(output_file, index=False)
            
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            print(f"  SUCCESS: {len(combined_df):,} rows in {execution_time:.1f}s")
            
            return True
            
        except Exception as e:
            print(f"  ERROR: Database query failed - {str(e)}")
            print(f"  INFO: Will try to use existing file if available...")
            
            # Try to use existing CSV file as fallback
            if os.path.exists(output_file):
                print(f"  FALLBACK: Using existing file - {output_file}")
                return True
            else:
                print(f"  FAILED: No fallback file available - {output_file}")
                return False
            
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    def process_voice_data(self):
        """Process the Voice data after queries complete"""
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Processing Voice data...")
        
        try:
            # Load the data
            picked_df = pd.read_csv('voice_picked_results.csv')
            remaining_df = pd.read_csv('voice_remaining_results.csv')
            order_drop_df = pd.read_csv('voice_order_drop_results.csv')
            
            # Load DA data if available
            try:
                da_picked_df = pd.read_csv('voice_da_picked_results.csv')
            except FileNotFoundError:
                da_picked_df = pd.DataFrame()
                print("  INFO: DA picked data not found, skipping")
            
            try:
                da_remaining_df = pd.read_csv('voice_da_remaining_results.csv')
            except FileNotFoundError:
                da_remaining_df = pd.DataFrame()
                print("  INFO: DA remaining data not found, skipping")
            
            # Process picked data
            if not picked_df.empty:
                # Convert operation_ts to datetime
                picked_df['operation_ts'] = pd.to_datetime(picked_df['operation_ts'])
                picked_df['hour'] = picked_df['operation_ts'].dt.hour
                picked_df['date'] = picked_df['operation_ts'].dt.date
                
                # Pivot picked data by section
                picked_by_section = picked_df.groupby('section_desc')['picked_unit_qty'].sum().reset_index()
                picked_by_section.to_csv('voice_picked_by_section.csv', index=False)
                
                # Hourly breakdown of cases processed
                hourly_breakdown = picked_df.groupby(['date', 'hour', 'section_desc'])['picked_unit_qty'].sum().reset_index()
                hourly_breakdown.to_csv('voice_hourly_breakdown.csv', index=False)
                
                # Daily totals
                daily_totals = picked_df.groupby(['date', 'section_desc'])['picked_unit_qty'].sum().reset_index()
                daily_totals.to_csv('voice_daily_totals.csv', index=False)
                
                print(f"  Processed picked data: {len(picked_df):,} records")
            
            # Process remaining data
            if not remaining_df.empty:
                # Convert create_ts to datetime
                remaining_df['create_ts'] = pd.to_datetime(remaining_df['create_ts'])
                remaining_df['create_date'] = remaining_df['create_ts'].dt.date
                
                # Cases by section that are remaining to pick
                remaining_by_section = remaining_df.groupby('section_desc')['cases'].sum().reset_index()
                remaining_by_section.to_csv('voice_remaining_by_section.csv', index=False)
                
                # Count of shipping_tag_id per date from create_ts
                shipping_tags_by_date = remaining_df.groupby('create_date')['shipping_tag_id'].count().reset_index()
                shipping_tags_by_date.columns = ['create_date', 'shipping_tag_count']
                shipping_tags_by_date.to_csv('voice_shipping_tags_by_date.csv', index=False)
                
                # Additional analytics
                remaining_summary = remaining_df.groupby(['section_desc', 'create_date']).agg({
                    'cases': 'sum',
                    'shipping_tag_id': 'count',
                    'dest_store_nbr': 'nunique'
                }).reset_index()
                remaining_summary.columns = ['section_desc', 'create_date', 'total_cases', 'shipping_tag_count', 'unique_stores']
                remaining_summary.to_csv('voice_remaining_summary.csv', index=False)
                
                print(f"  Processed remaining data: {len(remaining_df):,} records")
            
            # Process order drop data
            if not order_drop_df.empty:
                # Group by section_desc and sum pre_alloc
                order_drop_by_section = order_drop_df.groupby('section_desc')['pre_alloc'].sum().reset_index()
                order_drop_by_section.to_csv('voice_order_drop_by_section.csv', index=False)
                
                print(f"  Processed order drop data: {len(order_drop_df):,} records")
            
            # Process DA picked data
            if not da_picked_df.empty:
                # Convert operation_ts to datetime
                da_picked_df['operation_ts'] = pd.to_datetime(da_picked_df['operation_ts'])
                da_picked_df['date'] = da_picked_df['operation_ts'].dt.date
                
                # Use hr_nbr from query (not hour extracted from timestamp)
                # Convert hour_nbr to integer if it's a string
                if 'hour_nbr' in da_picked_df.columns:
                    da_picked_df['hour'] = pd.to_numeric(da_picked_df['hour_nbr'], errors='coerce').fillna(0).astype(int)
                else:
                    # Fallback to extracting from timestamp if hour_nbr not present
                    da_picked_df['hour'] = da_picked_df['operation_ts'].dt.hour
                
                # DA picked by hour - pick_qty (for integration with hourly breakdown)
                da_picked_by_hour = da_picked_df.groupby('hour')['pick_qty'].sum().reset_index()
                da_picked_by_hour.to_csv('voice_da_picked_hourly.csv', index=False)
                
                # DA picked total - pick_qty
                da_picked_total = da_picked_df['pick_qty'].sum()
                da_picked_total_df = pd.DataFrame([{'total_pick_qty': da_picked_total}])
                da_picked_total_df.to_csv('voice_da_picked_total.csv', index=False)
                
                # DA picked detailed data (for Detailed Data tab)
                da_picked_df.to_csv('voice_da_picked_detailed.csv', index=False)
                
                print(f"  Processed DA picked data: {len(da_picked_df):,} records")
            
            # Process DA remaining to pick data
            if not da_remaining_df.empty:
                # Add rcv_qty to remaining to pick
                # Calculate remaining quantity (rcv_qty - ship_qty, where ship_qty is from the query)
                da_remaining_df['remaining_qty'] = da_remaining_df['rcv_qty']
                
                # DA remaining by date
                da_remaining_summary = da_remaining_df.groupby('dt_rcvd').agg({
                    'rcv_qty': 'sum',
                    'ship_qty': 'sum',
                    'remaining_qty': 'sum',
                    'rcv_unit_tag_id': 'count'
                }).reset_index()
                da_remaining_summary.columns = ['date', 'total_rcv_qty', 'total_ship_qty', 'total_remaining_qty', 'unit_count']
                da_remaining_summary.to_csv('voice_da_remaining_summary.csv', index=False)
                
                # DA remaining detailed data (for Detailed Data tab)
                da_remaining_df.to_csv('voice_da_remaining_detailed.csv', index=False)
                
                print(f"  Processed DA remaining data: {len(da_remaining_df):,} records")
            
            print("SUCCESS: Voice data processing completed")
            
        except Exception as e:
            print(f"ERROR: Failed to process Voice data: {e}")
    
    def refresh_data(self):
        """Run all SQL queries to refresh the data"""
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting data refresh...")
        
        # Query configurations - using Voice specific SQL queries
        queries = [
            {
                'query_file': 'Voice picked_query.sql',
                'output_file': 'voice_picked_results.csv',
                'description': 'Voice Picked Cases Query'
            },
            {
                'query_file': 'Voice_remaining_to_pick.sql', 
                'output_file': 'voice_remaining_results.csv',
                'description': 'Voice Remaining to Pick Query'
            },
            {
                'query_file': 'voice_order_drop.sql',
                'output_file': 'voice_order_drop_results.csv',
                'description': 'Voice Order Drop Query'
            },
            {
                'query_file': 'Voice DA picked_query.sql',
                'output_file': 'voice_da_picked_results.csv',
                'description': 'Voice DA Picked Query'
            },
            {
                'query_file': 'Voice_DA_remaining_to_pick.sql',
                'output_file': 'voice_da_remaining_results.csv',
                'description': 'Voice DA Remaining to Pick Query'
            }
        ]
        
        # Execute queries
        success_count = 0
        for query_config in queries:
            print(f"\n--- {query_config['description']} ---")
            if self.run_sql_query(query_config['query_file'], query_config['output_file']):
                success_count += 1
            time.sleep(1)  # Brief pause between queries
        
        if success_count > 0:
            print(f"\nSUCCESS: Data refresh completed. {success_count}/{len(queries)} queries successful.")
            
            # Process the voice data
            self.process_voice_data()
            
            # Refresh browser after data update
            if self.refresh_method == 'kill_reopen':
                self.kill_browser_tabs()
                time.sleep(2)
                webbrowser.open('http://localhost:8502')
            else:
                self.refresh_browser()
                
        else:
            print("WARNING: No queries were successful. Dashboard will show existing data.")
        
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Data refresh cycle completed.\n")
    
    def background_refresh_loop(self):
        """Background thread that refreshes data every hour"""
        while self.running:
            try:
                # Wait 1 hour (3600 seconds)
                for i in range(3600):
                    if not self.running:
                        break
                    time.sleep(1)
                
                if self.running:
                    self.refresh_data()
                    
            except Exception as e:
                print(f"ERROR: Background refresh failed: {e}")
                time.sleep(60)  # Wait 1 minute before trying again
    
    def launch_dashboard(self):
        """Launch the Streamlit tabbed dashboard"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Launching Voice Department dashboard...")
        
        try:
            # Launch Streamlit dashboard
            self.dashboard_process = subprocess.Popen([
                sys.executable, "-m", "streamlit", "run", 
                "voice_sstk_dashboard_tabs.py",
                "--server.address", "0.0.0.0",
                "--server.port", "8502",
                "--server.headless", "true",
                "--browser.gatherUsageStats", "false",
                "--theme.primaryColor", "#ffffff",
                "--theme.backgroundColor", "#050541",
                "--theme.secondaryBackgroundColor", "#262730",
                "--theme.textColor", "#ffffff"
            ])
            
            # Wait a moment for the server to start
            time.sleep(3)
            
            # Open browser
            webbrowser.open('http://localhost:8502')
            print("SUCCESS: Voice Department Dashboard launched at http://localhost:8502")
            print("INFO: Dark theme applied with colors: Background #050541, Text #ffffff")
            
            return True
            
        except Exception as e:
            print(f"ERROR: Failed to launch dashboard: {e}")
            return False
    
    def refresh_browser(self):
        """Refresh the browser tab showing the dashboard"""
        try:
            # This is a simple approach - open a new tab
            webbrowser.open('http://localhost:8502')
            print("INFO: Browser refresh requested")
        except Exception as e:
            print(f"WARNING: Could not refresh browser: {e}")
    
    def kill_browser_tabs(self):
        """Close existing browser tabs showing the dashboard"""
        try:
            # Find and kill browser processes showing localhost:8502
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = proc.info['cmdline']
                    if cmdline and any('localhost:8502' in str(arg) for arg in cmdline):
                        proc.terminate()
                        print(f"INFO: Closed browser tab (PID: {proc.info['pid']})")
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            print(f"WARNING: Could not close browser tabs: {e}")
    
    def cleanup(self):
        """Clean up processes and threads"""
        print("\nShutting down...")
        
        # Stop background refresh
        self.running = False
        
        # Wait for refresh thread to finish
        if self.refresh_thread and self.refresh_thread.is_alive():
            self.refresh_thread.join(timeout=2)
        
        # Terminate dashboard process
        if self.dashboard_process:
            self.dashboard_process.terminate()
            self.dashboard_process.wait()
            print("Dashboard process terminated")


def main():
    """Main function"""
    print("=" * 70)
    print("🎤 VOICE DEPARTMENT ORDER PROCESSING DASHBOARD - TABBED VERSION")
    print("=" * 70)
    print("This system will:")
    print("- Run Voice picked, remaining to pick, and DA SQL queries")
    print("- Process data with pivots and analytics")
    print("- Launch a tabbed dashboard with sections:")
    print("  • Picked Data by Section")
    print("  • Hourly Breakdown") 
    print("  • Remaining to Pick")
    print("  • DA (Direct Address) - Detailed Data and Hour by Hour")
    print("  • Analytics & Summary")
    print("- Refresh data every hour")
    print("=" * 70)
    
    # Initialize system
    system = VoiceOrderProcessingDashboardSystem()
    
    try:
        # Initial data refresh
        print("\nStep 1: Initial data refresh...")
        system.refresh_data()
        
        # Launch dashboard
        print("\nStep 2: Launching Voice Department dashboard...")
        if not system.launch_dashboard():
            print("ERROR: Failed to launch dashboard")
            return
        
        # Start background refresh thread
        print("\nStep 3: Starting background refresh (every hour)...")
        system.refresh_thread = threading.Thread(target=system.background_refresh_loop, daemon=True)
        system.refresh_thread.start()
        
        print("\n" + "=" * 70)
        print("🎯 VOICE DEPARTMENT SYSTEM RUNNING SUCCESSFULLY!")
        print("📊 Dashboard URL (Local): http://localhost:8502")
        print("🌐 Network Access: http://[YOUR_IP]:8502")
        print("🔄 Auto-refresh: Every hour")
        print("📋 Tabs: Picked Data | Hourly | Remaining | DA | Analytics")
        print("⏹  Press Ctrl+C to stop")
        print("=" * 70)
        
        # Keep main thread alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nReceived shutdown signal...")
    except Exception as e:
        print(f"ERROR: System failed: {e}")
    finally:
        system.cleanup()
        print("System shutdown complete.")


if __name__ == "__main__":
    main()
