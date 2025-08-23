import argparse 

def function_to_filter(text):
    print(f"Filtering text: {text}")
    
    # Split by commas and strip whitespace
    items = [item.strip() for item in text.split(',')]
    
    # Filter out items that start with "###"
    filtered_items = [item for item in items if not item.startswith('###')]
    
    print(f"Original items count: {len(items)}")
    print(f"Filtered items count: {len(filtered_items)}")
    
    # Save all filtered items to unchunked.txt (not split into 100 items)
    unchunked_output = ",".join(filtered_items)
    with open("fulloutput.txt", 'w') as f:
        f.write(unchunked_output)
    print(f"Written {len(filtered_items)} filtered items to fulloutput.txt")
    
    # Split into chunks of 100 items each
    chunk_size = 100
    chunks = [filtered_items[i:i + chunk_size] for i in range(0, len(filtered_items), chunk_size)]
    
    # Write to output files
    for i, chunk in enumerate(chunks):
        if i == 0:
            filename = "output.txt"
        else:
            filename = f"output{i}.txt"
        
        # Join items with commas and write to file
        output_text = ",".join(chunk)
        
        with open(filename, 'w') as f:
            f.write(output_text)
        
        print(f"Written {len(chunk)} items to {filename}")
    
    return filtered_items

def main():
    parser = argparse.ArgumentParser(description="TradingView filter")
    # No file argument needed - always use input.txt
    
    # Read the text from input.txt
    try:
        with open("B.txt", 'r') as f:
            text = f.read().strip()
        function_to_filter(text)
    except FileNotFoundError:
        print("Error: File 'input.txt' not found.")
    except Exception as e:
        print(f"Error reading file: {e}")
    return

if __name__ == "__main__":
    main()