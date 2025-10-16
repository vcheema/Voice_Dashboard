"""
Main runner script for Casepack Dashboard with Tabbed Interface
This script:
1. Runs SQL queries to get fresh data
2. Processes the data 
3. Launches the tabbed dashboard
4. Continuously refreshes every 10 minutes

Similar to run_dashboard.py but uses a tabbed interface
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


class CasepackDashboardTabsSystem:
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
            # Determine which SQL file to use (with fallback logic)
            if os.path.exists(sql_file):
                sql_file_to_use = sql_file
                print(f"  Using SQL file: {sql_file_to_use}")
            elif '_optimized.sql' in sql_file:
                # If optimized file doesn't exist, try the non-optimized version
                fallback_file = sql_file.replace('_optimized.sql', '.sql')
                if os.path.exists(fallback_file):
                    sql_file_to_use = fallback_file
                    print(f"  INFO: Optimized file not found, using fallback: {fallback_file}")
                else:
                    raise FileNotFoundError(f"Neither {sql_file} nor {fallback_file} found")
            else:
                raise FileNotFoundError(f"SQL file not found: {sql_file}")
            
            # Read SQL query
            with open(sql_file_to_use, 'r') as file:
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
    
    def refresh_data(self):
        """Run both SQL queries to refresh the data"""
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting data refresh...")
        
        # Query configurations - using optimized SQL queries
        queries = [
            {
                'query_file': 'processed_query_optimized.sql',
                'output_file': 'processed_results.csv',
                'description': 'Processed Cases Query (Optimized)'
            },
            {
                'query_file': 'remaining_to_pick_optimized.sql', 
                'output_file': 'remaining_to_pick_results.csv',
                'description': 'Remaining to Pick Query (Optimized)'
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
            
            # Refresh browser after data update
            if self.refresh_method == 'kill_reopen':
                self.kill_browser_tabs()
                time.sleep(2)
                webbrowser.open('http://localhost:8501')
            else:
                self.refresh_browser()
                
        else:
            print("WARNING: No queries were successful. Dashboard will show existing data.")
        
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Data refresh cycle completed.\n")
    
    def background_refresh_loop(self):
        """Background thread that refreshes data every 10 minutes"""
        while self.running:
            try:
                # Wait 10 minutes (600 seconds)
                for i in range(600):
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
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Launching tabbed dashboard...")
        
        try:
            # Launch Streamlit dashboard
            self.dashboard_process = subprocess.Popen([
                sys.executable, "-m", "streamlit", "run", 
                "drop_to_ship_dashboard_tabs.py",
                "--server.address", "localhost",
                "--server.port", "8501",
                "--server.headless", "true",
                "--browser.gatherUsageStats", "false"
            ])
            
            # Wait a moment for the server to start
            time.sleep(3)
            
            # Open browser
            webbrowser.open('http://localhost:8501')
            print("SUCCESS: Dashboard launched at http://localhost:8501")
            
            return True
            
        except Exception as e:
            print(f"ERROR: Failed to launch dashboard: {e}")
            return False
    
    def refresh_browser(self):
        """Refresh the browser tab showing the dashboard"""
        try:
            # This is a simple approach - open a new tab
            # For more sophisticated refresh, you'd need browser automation tools
            webbrowser.open('http://localhost:8501')
            print("INFO: Browser refresh requested")
        except Exception as e:
            print(f"WARNING: Could not refresh browser: {e}")
    
    def kill_browser_tabs(self):
        """Close existing browser tabs showing the dashboard"""
        try:
            # Find and kill browser processes showing localhost:8501
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = proc.info['cmdline']
                    if cmdline and any('localhost:8501' in str(arg) for arg in cmdline):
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
    print("=" * 60)
    print("🚀 CASEPACK ORDER PROCESSING DASHBOARD - TABBED VERSION")
    print("=" * 60)
    print("This system will:")
    print("- Run SQL queries to get fresh data")
    print("- Launch a tabbed dashboard with 4 sections:")
    print("  • Detail Data")
    print("  • Hourly Data") 
    print("  • Label Dates")
    print("  • Analytics")
    print("- Refresh data every 10 minutes")
    print("=" * 60)
    
    # Initialize system
    system = CasepackDashboardTabsSystem()
    
    try:
        # Initial data refresh
        print("\nStep 1: Initial data refresh...")
        system.refresh_data()
        
        # Launch dashboard
        print("\nStep 2: Launching tabbed dashboard...")
        if not system.launch_dashboard():
            print("ERROR: Failed to launch dashboard")
            return
        
        # Start background refresh thread
        print("\nStep 3: Starting background refresh (every 10 minutes)...")
        system.refresh_thread = threading.Thread(target=system.background_refresh_loop, daemon=True)
        system.refresh_thread.start()
        
        print("\n" + "=" * 60)
        print("🎯 SYSTEM RUNNING SUCCESSFULLY!")
        print("📊 Dashboard URL: http://localhost:8501")
        print("🔄 Auto-refresh: Every 10 minutes")
        print("📋 Tabs Available: Detail Data | Hourly Data | Label Dates | Analytics")
        print("⏹  Press Ctrl+C to stop")
        print("=" * 60)
        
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
