"""
StockLogic AI - Dataset Update Script
Shows how to update and re-ingest inventory policies
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ingest import DocumentIngester

def update_dataset(csv_path="data/inventory_policies.csv", docs_dir="data/docs"):
    """Update dataset with new policies"""
    print("🔄 Updating StockLogic AI Dataset")
    print("=" * 50)
    
    print(f"📁 CSV Path: {csv_path}")
    print(f"📁 Docs Directory: {docs_dir}")
    
    # Check if files exist
    if not os.path.exists(csv_path):
        print(f"❌ CSV file not found: {csv_path}")
        return False
    
    if not os.path.exists(docs_dir):
        print(f"📝 Creating docs directory: {docs_dir}")
        os.makedirs(docs_dir, exist_ok=True)
    
    # Initialize ingester
    ingester = DocumentIngester()
    
    try:
        # Ingest documents
        count = ingester.ingest_all(csv_path, docs_dir)
        
        print(f"✅ Successfully ingested {count} documents")
        print(f"📊 Vector database updated")
        print(f"🎯 Ready for queries")
        
        return True
        
    except Exception as e:
        print(f"❌ Ingestion failed: {str(e)}")
        return False

def show_dataset_info(csv_path="data/inventory_policies.csv"):
    """Show information about current dataset"""
    print(f"\n📊 Dataset Information: {csv_path}")
    print("=" * 50)
    
    try:
        import pandas as pd
        df = pd.read_csv(csv_path)
        
        print(f"📝 Total Policies: {len(df)}")
        print(f"📂 Categories: {', '.join(df['category'].unique())}")
        print(f"🌍 Regions: {', '.join(df['region'].unique())}")
        print(f"📋 Policy Types: {', '.join(df['policy_type'].unique())}")
        
        print(f"\n📋 Sample Policies:")
        for i, row in df.head(3).iterrows():
            print(f"   {i+1}. {row['category']} - {row['region']} - {row['policy_type']}")
            print(f"      Rule: {row['rule'][:80]}...")
        
    except Exception as e:
        print(f"❌ Error reading dataset: {str(e)}")

def main():
    """Main function to update dataset"""
    print("🚀 StockLogic AI Dataset Update Tool")
    print("=" * 60)
    
    # Show current dataset info
    show_dataset_info()
    
    print(f"\n🔄 Update Options:")
    print(f"1. Update with default dataset (data/inventory_policies.csv)")
    print(f"2. Update with custom dataset (data/custom_policies.csv)")
    print(f"3. Update with both datasets")
    
    # For demonstration, update with custom policies
    print(f"\n📝 Updating with custom policies...")
    
    # Check if custom policies exist
    custom_path = "data/custom_policies.csv"
    if os.path.exists(custom_path):
        success = update_dataset(custom_path)
        if success:
            print(f"\n✅ Custom dataset loaded successfully!")
            print(f"🌐 Start server: python main_fixed.py")
            print(f"🌐 Access at: http://localhost:8001")
        else:
            print(f"\n❌ Failed to load custom dataset")
    else:
        print(f"\n📝 Custom policies not found. Creating sample...")
        # The custom policies file was already created above
        success = update_dataset()
        if success:
            print(f"\n✅ Default dataset loaded successfully!")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
