def get_documents_from_files(folder_path="documents"):
    """Extract the most recent documentation from session history
    
    Args:
        folder_path: The path to the folder containing the documents
    """
    for file_name in os.path.join(folder_path, os.listdir(folder_path)):
        if file_name.endswith(".json"):
    with open(folder_path + "/check_package.json", 'r', encoding='utf-8') as f:
        check_package_doc = json.load(f)
    return check_package_doc