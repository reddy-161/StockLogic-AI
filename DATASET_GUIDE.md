# StockLogic AI - Dataset Management Guide

## 📚 How to Change and Update Datasets

This guide shows you how to modify, add, and update inventory policy data in StockLogic AI.

## 🎯 Quick Start

**To add your own policies:**
1. Edit `data/inventory_policies.csv` or create new CSV files
2. Add text documents to `data/docs/`
3. Run: `python update_dataset.py`

## 📁 Dataset Locations

### Primary CSV Dataset
- **File**: `data/inventory_policies.csv`
- **Format**: CSV with specific columns
- **Purpose**: Main inventory policies database

### Text Documents
- **Directory**: `data/docs/`
- **Supported formats**: `.txt`, `.md`
- **Purpose**: Additional policy documents

### Vector Database
- **Directory**: `vector_db/`
- **Type**: ChromaDB storage
- **Purpose**: Indexed embeddings for search

## 📋 CSV Format Requirements

Your CSV file must include these columns:

```csv
id,category,region,policy_type,condition,rule,action,description,formula,parameters,source
```

### Column Descriptions:
- **id**: Unique identifier (integer)
- **category**: Policy category (e.g., "Reorder Point", "Safety Stock")
- **region**: Geographic region (e.g., "North America", "APAC", "Europe")
- **policy_type**: Type of policy (e.g., "Basic Safety Stock", "High Variability")
- **condition**: When the policy applies
- **rule**: The actual rule or formula
- **action**: Recommended action
- **description**: Detailed explanation
- **formula**: Mathematical formula (optional)
- **parameters**: Formula parameters (optional)
- **source**: Source document or reference

## 🔧 Methods to Update Dataset

### Method 1: Edit Existing CSV

1. Open `data/inventory_policies.csv` in Excel or text editor
2. Add/modify rows following the format
3. Save the file
4. Re-ingest: `python ingest.py`

### Method 2: Create New CSV

1. Create a new CSV file with the required columns
2. Add your inventory policies
3. Use the ingest script with custom path:

```bash
python ingest.py --csv-path data/my_policies.csv
```

Or modify `ingest.py` to use your file path.

### Method 3: Add Text Documents

1. Create `.txt` or `.md` files in `data/docs/`
2. Add policy information in natural language
3. Re-ingest: `python ingest.py`

### Method 4: Use Update Script

The easiest method - use the provided update script:

```bash
python update_dataset.py
```

This script:
- Shows current dataset information
- Automatically detects and loads custom policies
- Re-ingests all data
- Provides feedback on success

## 📝 Example: Adding Company Policies

### Step 1: Create Custom CSV

Create `data/company_policies.csv`:

```csv
id,category,region,policy_type,condition,rule,action,description,formula,parameters,source
200,Reorder Point,Company,Standard Operations,Normal demand,ROP = (Daily Demand × Lead Time) + Safety Stock,Use company standard safety stock,Company reorder point policy,ROP = (DD × LT) + SS,DD=daily demand, LT=lead time, SS=safety stock,Company Inventory Handbook
201,Safety Stock,Company,High Service Level,99% service level,SS = Z × σ × √Lead Time,Maintain 99% service level,Company safety stock calculation,SS = Z × σ × √LT,Z=2.33 for 99%, σ=demand std dev, LT=lead time,Company SOP Manual
```

### Step 2: Update Dataset

```bash
python update_dataset.py
```

Or use API:

```bash
curl -X POST "http://localhost:8001/ingest" \
  -H "Content-Type: application/json" \
  -d '{"csv_path": "data/company_policies.csv"}'
```

## 🔄 Automatic Re-ingestion

The system automatically:
1. **Clears existing vector database**
2. **Loads all CSV data**
3. **Processes all text documents**
4. **Generates embeddings**
5. **Stores in ChromaDB**
6. **Updates search index**

## 📊 Dataset Statistics

After updating, you can check the dataset:

```bash
curl http://localhost:8001/health
```

Response includes:
- `vector_index_count`: Number of documents indexed
- `status`: System health

## 🎯 Best Practices

### CSV Quality
- Use consistent formatting
- Include all required columns
- Validate data before ingestion
- Use unique IDs for each policy

### Document Organization
- Group related policies together
- Use clear, descriptive categories
- Include region-specific policies
- Add source references

### Testing After Updates
1. Test search with new policies
2. Verify calculator functions
3. Check web interface displays
4. Validate API responses

## 🚨 Troubleshooting

### Common Issues

**Ingestion Fails:**
- Check CSV format and required columns
- Verify file paths exist
- Ensure no duplicate IDs

**Search Not Finding New Data:**
- Re-run ingestion
- Check vector database permissions
- Verify embeddings were generated

**Template Errors:**
- Restart server after updates
- Clear browser cache
- Check file permissions

## 📈 Scaling Considerations

### Large Datasets
- Batch process large CSV files
- Consider chunking strategies
- Monitor memory usage

### Multiple Data Sources
- Combine multiple CSV files
- Use consistent naming conventions
- Maintain data quality standards

## 🔍 Advanced Usage

### Custom Categories
Create your own policy categories:
- "Emergency Procedures"
- "Seasonal Adjustments"
- "Supplier-Specific Rules"
- "Product-Type Policies"

### Regional Customization
Add region-specific policies:
- Climate considerations
- Regulatory requirements
- Market-specific practices
- Cultural factors

## 📞 Support

For dataset issues:
1. Check this guide first
2. Review error logs
3. Test with sample data
4. Verify file formats

---

**Your custom inventory policies are now ready for use!** 🎉

The system will automatically index your new data and make it searchable through the web interface and API.
