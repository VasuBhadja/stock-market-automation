import argparse 

def function_to_filter(text, input_filename):
    print(f"Filtering text: {text}")
    
    # Split by commas and strip whitespace
    items = [item.strip() for item in text.split(',')]
    
    # Filter out items that start with "###"
    filtered_items = [item for item in items if not item.startswith('###')]
    
    print(f"Original items count: {len(items)}")
    print(f"Filtered items count: {len(filtered_items)}")
    
    # Save all filtered items to {inputfilename}_filtered.txt (not split into 100 items)
    full_output_filename = f"TV_Filter/{input_filename}_full_output_filtered.txt"
    unchunked_output = ",".join(filtered_items)
    with open(full_output_filename, 'w') as f:
        f.write(unchunked_output)
    print(f"Written {len(filtered_items)} filtered items to {full_output_filename}")
    
    # Split into chunks of 100 items each
    chunk_size = 100
    chunks = [filtered_items[i:i + chunk_size] for i in range(0, len(filtered_items), chunk_size)]
    
    # Write to output files
    for i, chunk in enumerate(chunks):
        if i == 0:
            filename = f"TV_Filter/{input_filename}_filtered.txt"
        else:
            filename = f"TV_Filter/{input_filename}_filtered{i}.txt"
        
        # Join items with commas and write to file
        output_text = ",".join(chunk)
        
        with open(filename, 'w') as f:
            f.write(output_text)
        
        print(f"Written {len(chunk)} items to {filename}")
    
    return filtered_items

def main():
    parser = argparse.ArgumentParser(description="TradingView filter")
    parser.add_argument("input_files", nargs="+", help="Input file names (without .txt extension)")
    
    args = parser.parse_args()
    
    print(f"Processing {len(args.input_files)} file(s): {args.input_files}")
    
    # Process each input file
    for input_file in args.input_files:
        print(f"\n{'='*50}")
        print(f"Processing: {input_file}")
        print(f"{'='*50}")
        
        # Construct the file path
        input_file_path = f"ExportFromTradingView/{input_file}.txt"
        
        # Read the text from the specified input file
        try:
            with open(input_file_path, 'r', encoding='utf-8') as f:
                text = f.read().strip()
            function_to_filter(text, input_file)
            print(f"✓ Successfully processed {input_file}")
        except FileNotFoundError:
            print(f"✗ Error: File '{input_file_path}' not found.")
        except Exception as e:
            print(f"✗ Error reading file '{input_file}': {e}")
    
    print(f"\n{'='*50}")
    print(f"Completed processing all {len(args.input_files)} file(s)")
    print(f"{'='*50}")
    return

if __name__ == "__main__":
    main()