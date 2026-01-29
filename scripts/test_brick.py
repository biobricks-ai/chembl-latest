import pyarrow.parquet as pq
import sys
import os

def test_brick():
    brick_path = "brick/data.parquet"
    if not os.path.exists(brick_path):
        print("brick/data.parquet not found")
        sys.exit(1)
        
    try:
        table = pq.read_table(brick_path)
        print(f"Successfully read parquet. Rows: {table.num_rows}")
        
        if table.num_rows == 0:
            print("Table is empty")
            sys.exit(1)
            
        expected_cols = ["chembl_id", "canonical_smiles", "activity_id", "standard_value"]
        for col in expected_cols:
            if col not in table.column_names:
                print(f"Missing column: {col}")
                sys.exit(1)
                
        print("Basic validation passed")
        
    except Exception as e:
        print(f"Error reading parquet: {e}")
        sys.exit(1)

if __name__ == "__main__":
    test_brick()
