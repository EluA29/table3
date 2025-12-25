Python 3.14.2 (tags/v3.14.2:df79316, Dec  5 2025, 17:18:21) [MSC v.1944 64 bit (AMD64)] on win32
Enter "help" below or click "Help" above for more information.
import smtplib
import datetime
import json
import os
import re
import threading
import time
import schedule
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime as dt
from typing import List, Dict, Optional

class AutomatedTableCleaningSystem:
    def __init__(self):
        """Initialize the automated table cleaning system"""
        self.cleaners: List[Dict] = []
        self.cleaning_schedule: List[Dict] = []
        self.settings = {
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'email_sender': '',
            'email_password': '',
            'auto_email': False,
            'email_time': '09:00',  # Default reminder time
            'email_days': ['Monday', 'Wednesday', 'Friday'],  # Days to send reminders
            'reminder_frequency': 'daily',  # daily, weekly, custom
            'last_email_sent': None
        }
        self.scheduler_thread = None
        self.scheduler_running = False
        self.load_data()
    
    def display_menu(self):
        """Display the main menu"""
        print("\n" + "="*60)
        print("AUTOMATED TABLE CLEANING SYSTEM")
        print("="*60)
        print("1.  Add Cleaner")
        print("2.  View All Cleaners")
        print("3.  Mark Table as Cleaned")
        print("4.  Show Whose Turn It Is")
        print("5.  Send Manual Email Reminder")
        print("6.  View Cleaning History")
        print("7.  Configure Email & Automation Settings")
        print("8.  View/Edit Automation Schedule")
        print("9.  Remove Cleaner")
        print("10. View System Status")
        print("11. Save and Exit")
        print("="*60)
        
        # Show automation status
        status = "✓ ACTIVE" if self.settings['auto_email'] else "✗ INACTIVE"
        print(f"   [Auto-reminders: {status}]")
        if self.settings['auto_email']:
            print(f"   [Scheduled: {self.settings['email_time']} on {', '.join(self.settings['email_days'])}]")
        print("="*60)
    
    def validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def add_cleaner(self):
        """Add a new cleaner"""
        print("\n" + "-"*40)
        print("ADD NEW CLEANER")
        print("-"*40)
        
        name = input("Enter cleaner's name: ").strip()
        while not name:
            print("Name cannot be empty!")
            name = input("Enter cleaner's name: ").strip()
        
        email = input("Enter cleaner's email: ").strip()
        while not self.validate_email(email):
            print("Invalid email format! Example: user@example.com")
            email = input("Enter cleaner's email: ").strip()
        
        cleaner = {
            'id': len(self.cleaners) + 1,
            'name': name,
            'email': email,
            'last_cleaned': None,
            'times_cleaned': 0,
            'email_preferences': {
                'receive_reminders': True,
                'last_reminded': None
            }
        }
        
        self.cleaners.append(cleaner)
        print(f"\n✓ Cleaner '{name}' added successfully!")
    
    def get_next_cleaner(self) -> Optional[Dict]:
        """Determine whose turn it is to clean"""
        if not self.cleaners:
            return None
        
        # Filter cleaners who want reminders
        eligible_cleaners = [c for c in self.cleaners 
                           if c['email_preferences']['receive_reminders']]
        
        if not eligible_cleaners:
            return None
        
        # Find cleaner who cleaned the longest time ago
        next_cleaner = min(
            eligible_cleaners,
            key=lambda x: x['last_cleaned'] if x['last_cleaned'] else dt.min
        )
        
        return next_cleaner
    
    def show_whose_turn(self):
        """Display who should clean next"""
        print("\n" + "-"*40)
        print("CLEANING ROTATION")
        print("-"*40)
        
        next_cleaner = self.get_next_cleaner()
        
        if next_cleaner:
            print(f"\n✨ NEXT UP: {next_cleaner['name'].upper()} ✨")
            print(f"   Email: {next_cleaner['email']}")
            
            if next_cleaner['last_cleaned']:
                days_ago = (dt.now() - next_cleaner['last_cleaned']).days
                print(f"   Last cleaned: {days_ago} day(s) ago")
            else:
                print("   Last cleaned: Never")
            
            print(f"   Times cleaned: {next_cleaner['times_cleaned']}")
            
            # Show upcoming schedule
            print("\n📅 Upcoming rotation:")
            sorted_cleaners = sorted(
                [c for c in self.cleaners if c['email_preferences']['receive_reminders']],
                key=lambda x: x['last_cleaned'] if x['last_cleaned'] else dt.min
            )
            
            for i, cleaner in enumerate(sorted_cleaners, 1):
                status = "✓" if cleaner == next_cleaner else " "
                last_clean = cleaner['last_cleaned'].strftime("%Y-%m-%d") if cleaner['last_cleaned'] else "Never"
                print(f"   {status} {i}. {cleaner['name']} (Last: {last_clean})")
        else:
            print("No cleaners available or all have opted out of reminders.")
    
    def mark_as_cleaned(self):
        """Mark table as cleaned and update rotation"""
        print("\n" + "-"*40)
        print("RECORD CLEANING")
        print("-"*40)
        
        if not self.cleaners:
            print("No cleaners available.")
            return
        
        self.show_whose_turn()
        next_cleaner = self.get_next_cleaner()
        
        if not next_cleaner:
            print("\nNo eligible cleaner found.")
            return
        
        confirm = input(f"\nConfirm {next_cleaner['name']} cleaned the table? (yes/no): ").lower()
        
        if confirm in ['yes', 'y']:
            current_time = dt.now()
            next_cleaner['last_cleaned'] = current_time
            next_cleaner['times_cleaned'] += 1
            
            # Record in history
            self.cleaning_schedule.append({
                'cleaner_id': next_cleaner['id'],
                'cleaner_name': next_cleaner['name'],
                'timestamp': current_time,
                'date': current_time.strftime("%Y-%m-%d"),
                'time': current_time.strftime("%H:%M:%S")
            })
            
            print(f"\n✓ Table cleaning recorded!")
            print(f"   Cleaner: {next_cleaner['name']}")
            print(f"   Date: {current_time.strftime('%B %d, %Y')}")
            print(f"   Time: {current_time.strftime('%I:%M %p')}")
            
            # Auto-send confirmation email
            if self.settings['auto_email'] and self.settings['email_sender']:
                self.send_confirmation_email(next_cleaner)
        else:
            # Allow selecting a different cleaner
            print("\nSelect who cleaned the table:")
            for i, cleaner in enumerate(self.cleaners, 1):
                print(f"{i}. {cleaner['name']}")
            
            try:
                choice = int(input("\nEnter number: "))
                if 1 <= choice <= len(self.cleaners):
                    cleaner = self.cleaners[choice-1]
                    current_time = dt.now()
                    cleaner['last_cleaned'] = current_time
                    cleaner['times_cleaned'] += 1
                    
                    self.cleaning_schedule.append({
                        'cleaner_id': cleaner['id'],
                        'cleaner_name': cleaner['name'],
                        'timestamp': current_time,
                        'date': current_time.strftime("%Y-%m-%d"),
                        'time': current_time.strftime("%H:%M:%S")
                    })
                    
                    print(f"\n✓ Table cleaning recorded for {cleaner['name']}!")
            except (ValueError, IndexError):
                print("Invalid selection. Cleaning not recorded.")
    
    def send_confirmation_email(self, cleaner: Dict):
        """Send confirmation email after cleaning"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.settings['email_sender']
            msg['To'] = cleaner['email']
            msg['Subject'] = "Table Cleaning Confirmation"
            
            body = f"""
            Dear {cleaner['name']},
            
            Thank you for cleaning the table!
            
            Your cleaning has been recorded in our system:
            • Date: {dt.now().strftime('%B %d, %Y')}
            • Time: {dt.now().strftime('%I:%M %p')}
            • Total cleanings by you: {cleaner['times_cleaned']}
            
            Your next turn will be automatically scheduled based on the rotation.
            
            Thank you for helping keep our space clean!
            
            Best regards,
            Automated Table Cleaning System
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            with smtplib.SMTP(self.settings['smtp_server'], self.settings['smtp_port']) as server:
                server.starttls()
                server.login(self.settings['email_sender'], self.settings['email_password'])
                server.send_message(msg)
                
            print(f"✓ Confirmation email sent to {cleaner['name']}")
        except Exception as e:
            print(f"✗ Could not send confirmation email: {e}")
    
    def send_automated_reminder(self):
        """Automatically send reminder to next cleaner"""
        if not self.settings['auto_email']:
            return
        
        if not self.settings['email_sender'] or not self.settings['email_password']:
            print("⚠️ Email settings not configured for automation")
            return
        
        next_cleaner = self.get_next_cleaner()
        
        if not next_cleaner:
            print("⚠️ No eligible cleaner for automated reminder")
            return
        
        # Check if we sent a reminder recently (within 24 hours)
        if next_cleaner['email_preferences']['last_reminded']:
            last_reminded = next_cleaner['email_preferences']['last_reminded']
            hours_since = (dt.now() - last_reminded).total_seconds() / 3600
            if hours_since < 24:
                print(f"⚠️ Reminder already sent to {next_cleaner['name']} recently")
                return
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.settings['email_sender']
            msg['To'] = next_cleaner['email']
            msg['Subject'] = "🔔 Table Cleaning Reminder"
            
            # Calculate days since last cleaned
            if next_cleaner['last_cleaned']:
                days_since = (dt.now() - next_cleaner['last_cleaned']).days
                last_clean_info = f"{days_since} day(s) ago"
            else:
                last_clean_info = "Never (this is your first time!)"
            
            body = f"""
            ⭐ TABLE CLEANING REMINDER ⭐
            
            Hello {next_cleaner['name']},
            
            It's YOUR TURN to clean the table today!
            
            📊 Your Cleaning Stats:
            • Last cleaned: {last_clean_info}
            • Total times cleaned: {next_cleaner['times_cleaned']}
            
            🧼 Cleaning Checklist:
            1. Clear all items from the table
            2. Wipe the surface with cleaner
            3. Dry with a clean cloth
            4. Organize items neatly after cleaning
            5. Dispose of any trash
            
            ⏰ Please complete cleaning by end of day.
            
            Once you've cleaned the table, please mark it as completed in the system.
            
            Thank you for keeping our workspace clean and organized!
            
            Best regards,
            Automated Table Cleaning System
            --
            This is an automated reminder.
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            with smtplib.SMTP(self.settings['smtp_server'], self.settings['smtp_port']) as server:
                server.starttls()
                server.login(self.settings['email_sender'], self.settings['email_password'])
                server.send_message(msg)
            
            # Update last reminded time
            next_cleaner['email_preferences']['last_reminded'] = dt.now()
            self.settings['last_email_sent'] = dt.now().isoformat()
            
            print(f"\n✅ AUTOMATED REMINDER SENT:")
            print(f"   To: {next_cleaner['name']}")
            print(f"   Email: {next_cleaner['email']}")
            print(f"   Time: {dt.now().strftime('%I:%M %p')}")
            
        except Exception as e:
            print(f"❌ Failed to send automated reminder: {e}")
    
    def configure_automation_settings(self):
        """Configure automated email settings"""
        print("\n" + "="*50)
        print("AUTOMATION CONFIGURATION")
        print("="*50)
        
        # Email settings
        print("\n📧 EMAIL SETTINGS:")
        self.settings['email_sender'] = input("Sender email: ").strip() or self.settings['email_sender']
        
        if not self.settings['email_sender']:
            print("⚠️ Email sender not set. Automation may not work.")
        
        # Don't show password input if already set (for security)
        if not self.settings['email_password']:
            self.settings['email_password'] = input("Email password/app password: ").strip()
        
        # Automation schedule
        print("\n⏰ SCHEDULE SETTINGS:")
        
        # Enable/disable automation
        auto = input("Enable automated reminders? (yes/no): ").lower()
        self.settings['auto_email'] = auto in ['yes', 'y', '1', 'true']
        
        if self.settings['auto_email']:
            # Set reminder time
            while True:
                time_input = input("Reminder time (HH:MM, 24-hour format): ").strip()
                if time_input and re.match(r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$', time_input):
                    self.settings['email_time'] = time_input
                    break
                print("Invalid time format. Use HH:MM (e.g., 09:00 or 14:30)")
            
            # Set days
            print("\nSelect days for reminders:")
            days_map = {
                '1': 'Monday',
                '2': 'Tuesday', 
                '3': 'Wednesday',
                '4': 'Thursday',
                '5': 'Friday',
                '6': 'Saturday',
                '7': 'Sunday'
            }
            
            print("1. Monday    2. Tuesday    3. Wednesday    4. Thursday")
            print("5. Friday    6. Saturday    7. Sunday")
            print("8. Weekdays only (Mon-Fri)")
            print("9. Everyday")
            
            choice = input("\nEnter numbers separated by commas (e.g., 1,3,5): ").strip()
            
            if choice == '8':
                self.settings['email_days'] = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
            elif choice == '9':
                self.settings['email_days'] = list(days_map.values())
            else:
                selected_days = []
                for num in choice.split(','):
                    num = num.strip()
                    if num in days_map:
                        selected_days.append(days_map[num])
                if selected_days:
                    self.settings['email_days'] = selected_days
            
            print(f"\n✅ Automation scheduled:")
            print(f"   Time: {self.settings['email_time']}")
            print(f"   Days: {', '.join(self.settings['email_days'])}")
            
            # Start/restart scheduler
            self.setup_scheduler()
        
        print("\n✅ Settings saved!")
    
    def setup_scheduler(self):
        """Setup and start the automated scheduler"""
        if self.scheduler_running:
            schedule.clear()
        
        if self.settings['auto_email']:
            # Convert day names to schedule format
            day_map = {
                'Monday': schedule.every().monday,
                'Tuesday': schedule.every().tuesday,
                'Wednesday': schedule.every().wednesday,
                'Thursday': schedule.every().thursday,
                'Friday': schedule.every().friday,
                'Saturday': schedule.every().saturday,
                'Sunday': schedule.every().sunday
            }
            
            for day in self.settings['email_days']:
                if day in day_map:
                    day_map[day].at(self.settings['email_time']).do(self.send_automated_reminder)
            
            # Start scheduler thread if not already running
            if not self.scheduler_running:
                self.scheduler_running = True
                self.scheduler_thread = threading.Thread(target=self.run_scheduler, daemon=True)
                self.scheduler_thread.start()
                print("✅ Scheduler started!")
        else:
            self.scheduler_running = False
    
    def run_scheduler(self):
        """Run the schedule in a separate thread"""
        print("🔄 Background scheduler running...")
        while self.scheduler_running:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    
    def view_automation_schedule(self):
        """View and edit automation schedule"""
        print("\n" + "="*50)
        print("AUTOMATION SCHEDULE")
        print("="*50)
        
        print(f"\nStatus: {'✅ ACTIVE' if self.settings['auto_email'] else '❌ INACTIVE'}")
        
        if self.settings['auto_email']:
            print(f"Reminder Time: {self.settings['email_time']}")
            print(f"Days: {', '.join(self.settings['email_days'])}")
            print(f"Email From: {self.settings['email_sender']}")
            
            if self.settings['last_email_sent']:
                last_sent = dt.fromisoformat(self.settings['last_email_sent'])
                print(f"Last Reminder Sent: {last_sent.strftime('%Y-%m-%d %H:%M')}")
            
            print("\nOptions:")
            print("1. Send test reminder now")
            print("2. Edit schedule")
            print("3. Toggle automation on/off")
            print("4. Back to menu")
            
            choice = input("\nEnter choice: ").strip()
            
            if choice == '1':
                print("\nSending test reminder...")
                self.send_automated_reminder()
            elif choice == '2':
                self.configure_automation_settings()
            elif choice == '3':
                self.settings['auto_email'] = not self.settings['auto_email']
                status = "enabled" if self.settings['auto_email'] else "disabled"
                print(f"\nAutomation {status}!")
                self.setup_scheduler()
        else:
            print("\nAutomation is currently disabled.")
            enable = input("Enable automation? (yes/no): ").lower()
            if enable in ['yes', 'y']:
                self.configure_automation_settings()
    
    def view_system_status(self):
        """Display system status and statistics"""
        print("\n" + "="*50)
        print("SYSTEM STATUS")
        print("="*50)
        
        # Basic stats
        print(f"\n📊 Statistics:")
        print(f"   Total cleaners: {len(self.cleaners)}")
        print(f"   Total cleanings recorded: {len(self.cleaning_schedule)}")
        
        if self.cleaners:
            avg_cleanings = sum(c['times_cleaned'] for c in self.cleaners) / len(self.cleaners)
            print(f"   Average cleanings per person: {avg_cleanings:.1f}")
        
        # Next cleaning info
        next_cleaner = self.get_next_cleaner()
        if next_cleaner:
            print(f"\n👤 Next in rotation: {next_cleaner['name']}")
            if next_cleaner['last_cleaned']:
                days = (dt.now() - next_cleaner['last_cleaned']).days
                print(f"   Days since last clean: {days}")
        
        # Automation status
        print(f"\n🤖 Automation: {'✅ ACTIVE' if self.settings['auto_email'] else '❌ INACTIVE'}")
        if self.settings['auto_email']:
            print(f"   Next reminder scheduled for: {self.settings['email_time']}")
            print(f"   Days: {', '.join(self.settings['email_days'])}")
        
        # Recent activity
        if self.cleaning_schedule:
            print(f"\n📈 Recent activity:")
            recent = self.cleaning_schedule[-5:]  # Last 5 entries
            for entry in reversed(recent):
                print(f"   • {entry['cleaner_name']} - {entry['date']} {entry['time']}")
    
    def save_data(self):
        """Save all data to file"""
        data = {
            'cleaners': self.cleaners,
            'cleaning_schedule': self.cleaning_schedule,
            'settings': self.settings
        }
        
        # Convert datetime objects to strings
        for cleaner in data['cleaners']:
            for key in ['last_cleaned', 'email_preferences.last_reminded']:
                parts = key.split('.')
                if len(parts) == 1:
                    if cleaner[key] and isinstance(cleaner[key], dt):
                        cleaner[key] = cleaner[key].isoformat()
                elif len(parts) == 2:
                    if parts[0] in cleaner and parts[1] in cleaner[parts[0]]:
                        val = cleaner[parts[0]][parts[1]]
                        if val and isinstance(val, dt):
                            cleaner[parts[0]][parts[1]] = val.isoformat()
        
        for record in data['cleaning_schedule']:
            if 'timestamp' in record and isinstance(record['timestamp'], dt):
                record['timestamp'] = record['timestamp'].isoformat()
        
        try:
            with open('automated_cleaning_data.json', 'w') as f:
                json.dump(data, f, indent=4)
            print("\n✅ All data saved successfully!")
        except Exception as e:
            print(f"\n❌ Error saving data: {e}")
    
    def load_data(self):
        """Load data from file"""
        try:
            if os.path.exists('automated_cleaning_data.json'):
                with open('automated_cleaning_data.json', 'r') as f:
                    data = json.load(f)
                
                # Restore datetime objects
                def restore_datetime(obj):
                    if isinstance(obj, dict):
                        for key, value in obj.items():
                            if isinstance(value, str):
                                try:
                                    obj[key] = dt.fromisoformat(value)
                                except (ValueError, TypeError):
                                    pass
                            elif isinstance(value, dict):
                                restore_datetime(value)
                    elif isinstance(obj, list):
                        for item in obj:
                            restore_datetime(item)
                
                restore_datetime(data)
                
                self.cleaners = data.get('cleaners', [])
                self.cleaning_schedule = data.get('cleaning_schedule', [])
                self.settings = data.get('settings', self.settings)
                
                print("✅ Previous data loaded successfully!")
                
                # Restart scheduler if automation was enabled
                if self.settings['auto_email']:
                    self.setup_scheduler()
        except Exception as e:
            print(f"ℹ️ Starting with fresh data. ({e})")
    
    def run(self):
        """Main program loop"""
        print("\n" + "="*60)
        print("🤖 AUTOMATED TABLE CLEANING SYSTEM")
        print("="*60)
        print("System starting...")
        
        if self.settings['auto_email']:
            print("✅ Automated reminders: ACTIVE")
            self.setup_scheduler()
        
        while True:
            self.display_menu()
            
            try:
                choice = input("\nEnter your choice (1-11): ").strip()
                
                if choice == '1':
                    self.add_cleaner()
                elif choice == '2':
                    self.view_cleaners()
                elif choice == '3':
                    self.mark_as_cleaned()
                elif choice == '4':
                    self.show_whose_turn()
                elif choice == '5':
                    # Manual email reminder
                    print("\nSending manual reminder...")
                    self.send_automated_reminder()
                elif choice == '6':
                    self.view_cleaning_history()
                elif choice == '7':
                    self.configure_automation_settings()
                elif choice == '8':
                    self.view_automation_schedule()
                elif choice == '9':
                    self.remove_cleaner()
                elif choice == '10':
                    self.view_system_status()
                elif choice == '11':
                    self.save_data()
                    self.scheduler_running = False
                    print("\n" + "="*60)
                    print("Thank you for using the Automated Table Cleaning System!")
                    print("Goodbye! 👋")
                    print("="*60)
                    break
                else:
                    print("\n❌ Invalid choice! Please enter 1-11.")
                
            except KeyboardInterrupt:
                print("\n\n⚠️ Program interrupted. Saving data...")
                self.save_data()
                self.scheduler_running = False
                break
            except Exception as e:
                print(f"\n❌ An error occurred: {e}")
                print("Please try again.")

    # Additional helper methods (kept from previous version)
    def view_cleaners(self):
        """Display all cleaners"""
        if not self.cleaners:
            print("\nNo cleaners found.")
            return
        
        print("\n" + "="*50)
        print("ALL CLEANERS")
        print("="*50)
        
        for cleaner in self.cleaners:
            print(f"\nID: {cleaner['id']}")
            print(f"Name: {cleaner['name']}")
            print(f"Email: {cleaner['email']}")
            print(f"Times Cleaned: {cleaner['times_cleaned']}")
            print(f"Receives Reminders: {'Yes' if cleaner['email_preferences']['receive_reminders'] else 'No'}")
            if cleaner['last_cleaned']:
                print(f"Last Cleaned: {cleaner['last_cleaned'].strftime('%Y-%m-%d %H:%M')}")
            print("-" * 30)
    
    def view_cleaning_history(self):
        """Display cleaning history"""
        if not self.cleaning_schedule:
            print("\nNo cleaning history available.")
            return
        
        print("\n" + "="*50)
        print("CLEANING HISTORY")
        print("="*50)
        
        for i, record in enumerate(reversed(self.cleaning_schedule), 1):
            print(f"{i}. {record['cleaner_name']} - {record['date']} at {record['time']}")
            if i >= 20:  # Limit display to 20 most recent
...                 remaining = len(self.cleaning_schedule) - 20
...                 if remaining > 0:
...                     print(f"... and {remaining} more entries")
...                 break
...     
...     def remove_cleaner(self):
...         """Remove a cleaner"""
...         if not self.cleaners:
...             print("\nNo cleaners to remove.")
...             return
...         
...         self.view_cleaners()
...         
...         try:
...             cleaner_id = int(input("\nEnter cleaner ID to remove: "))
...             cleaner = next((c for c in self.cleaners if c['id'] == cleaner_id), None)
...             
...             if cleaner:
...                 confirm = input(f"Remove {cleaner['name']}? (yes/no): ").lower()
...                 if confirm in ['yes', 'y']:
...                     self.cleaners.remove(cleaner)
...                     # Reassign IDs
...                     for i, c in enumerate(self.cleaners, 1):
...                         c['id'] = i
...                     print(f"\n✅ Cleaner '{cleaner['name']}' removed!")
...             else:
...                 print(f"\n❌ No cleaner with ID {cleaner_id}")
...         except ValueError:
...             print("\n❌ Please enter a valid ID number!")
... 
... 
... def main():
...     """Main function"""
...     system = AutomatedTableCleaningSystem()
...     system.run()
... 
... 
... if __name__ == "__main__":
