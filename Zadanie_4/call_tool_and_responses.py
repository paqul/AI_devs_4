# Check if the model wants to call a tool
import json
from tools_logistics import get_documents_from_files, fill_declaration, save_declaration_to_file
from api_key_openai import api_key_ai_devs_4_api
from openai import OpenAI
from api_key_openai import my_api_key, session_id


def call_tool_and_get_response(msg_response, messages):
    if msg_response.tool_calls:
        print(f"\nTool calls detected: {len(msg_response.tool_calls)}")
        
        # Add the assistant's message with tool_calls
        messages.append(msg_response)
        
        # Process each tool call
        for tool_call in msg_response.tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            
            print(f"\nExecuting tool: {function_name}")
            print(f"Arguments: {function_args}")
            
            # Execute the appropriate function
            if function_name == "get_documents_from_files":
                # Call the actual Python function
                function_response = get_documents_from_files()
                print(f"\nRetrieved {len(function_response)} documents")
            elif function_name == "fill_declaration":
                # Call the fill_declaration function
                function_response = fill_declaration()
                print(f"\nGenerated declaration: {function_response}")
            elif function_name == "save_declaration_to_file":
                declaration = function_args.get("declaration")
                session_id = function_args.get("session_id", "default")
                # If declaration not provided, the function will generate it internally
                file_path = save_declaration_to_file(declaration, session_id)
                function_response = {"status": "Declaration saved to file", "file_path": str(file_path)}
                print(f"\nDeclaration saved to file for session {session_id}")
            else:
                function_response = {"error": "Unknown function"}
            
            # Add tool response to messages
            # Convert response to string: JSON-encode lists/dicts, or use as-is for strings
            if isinstance(function_response, (list, dict)):
                content_str = json.dumps(function_response, ensure_ascii=False)
            else:
                content_str = str(function_response)
            
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": function_name,
                "content": content_str
            })
        
        # Get final response from model with tool results
        print("\nGetting final response from OpenAI with tool results...")
        client = OpenAI(api_key=my_api_key)
        final_response = client.chat.completions.create(
            model="gpt-4o-mini",
            max_tokens=2000,
            messages=messages
        )
        actual_message = final_response.choices[0].message.content
        print(f"\nFinal response: {actual_message[:200]}...")
    else:
        # No tool calls, use direct response
        actual_message = msg_response.content
        print(f"\nDirect response (no tool calls): {actual_message[:200]}...")
    return actual_message