import tarfile
import os
import sqlite3
import pandas as pd
import glob
import sys
import shutil

def main():
    download_dir = "download"
    # Find the downloaded tar.gz
    tar_files = glob.glob(os.path.join(download_dir, "*sqlite.tar.gz"))
    if not tar_files:
        print("No sqlite tar.gz found in download directory")
        sys.exit(1)
        
    tar_path = tar_files[0]
    extract_dir = "download/extracted"
    
    if not os.path.exists(extract_dir):
        print(f"Extracting {tar_path}...")
        with tarfile.open(tar_path, "r:gz") as tar:
            tar.extractall(path=extract_dir)
            
    # Find the .db file
    db_files = glob.glob(os.path.join(extract_dir, "**/*.db"), recursive=True)
    if not db_files:
        print("No .db file found in extracted directory")
        sys.exit(1)
        
    db_path = db_files[0]
    print(f"Using database: {db_path}")
    
    conn = sqlite3.connect(db_path)
    
    query = """
    SELECT
        md.chembl_id,
        cs.canonical_smiles,
        cs.standard_inchi,
        cs.standard_inchi_key,
        act.activity_id,
        act.standard_type,
        act.standard_relation,
        act.standard_value,
        act.standard_units,
        act.pchembl_value,
        ass.assay_id,
        ass.description as assay_description,
        ass.assay_type,
        td.chembl_id as target_chembl_id,
        td.pref_name as target_name,
        td.organism as target_organism
    FROM molecule_dictionary md
    JOIN compound_structures cs ON md.molregno = cs.molregno
    JOIN activities act ON md.molregno = act.molregno
    JOIN assays ass ON act.assay_id = ass.assay_id
    LEFT JOIN target_dictionary td ON ass.tid = td.tid
    WHERE cs.canonical_smiles IS NOT NULL
    """
    
    os.makedirs("brick", exist_ok=True)
    parquet_path = "brick/data.parquet"
    
    # Process in chunks to avoid OOM
    chunksize = 100000
    first_chunk = True
    
    # We will write to a single parquet file using pyarrow.Table
    # Or append to parquet file if supported, but pyarrow usually prefers writing once or using dataset API.
    # Since the dataset is large, writing multiple partition files might be better, 
    # but BioBricks usually expects 'brick/data.parquet' (can be a folder with partition files, or single file).
    # "dcat:downloadURL": "brick/data.parquet" implies a file or a folder treated as a dataset.
    # Parquet datasets (folders) are standard.
    
    # However, for simplicity and compatibility with the requirements:
    # "brick/data.parquet" -> Let's try to make it a single file if possible, or a directory.
    # If it's a directory, dvc handles it fine.
    # But let's check if we can stream write to a single parquet file.
    # PyArrow ParquetWriter allows this.
    
    import pyarrow as pa
    import pyarrow.parquet as pq
    
    print("Executing query and writing to parquet...")
    
    writer = None
    count = 0
    
    try:
        for chunk in pd.read_sql_query(query, conn, chunksize=chunksize):
            table = pa.Table.from_pandas(chunk)
            if writer is None:
                writer = pq.ParquetWriter(parquet_path, table.schema, compression='snappy')
            
            writer.write_table(table)
            count += len(chunk)
            print(f"Processed {count} rows", end='\r')
            
    finally:
        if writer:
            writer.close()
        conn.close()
        
    print(f"\nFinished. Total rows: {count}")
    
    # cleanup extraction to save space? Optional. 
    # Usually we keep 'download' as cached stage, but extracted files can be huge.
    # I'll leave them for now.

if __name__ == "__main__":
    main()
