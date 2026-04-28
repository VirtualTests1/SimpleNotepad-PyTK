import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, font, colorchooser
import re
import os

auto_save_enabled = False
auto_save_interval = 60000  # 60 seconds in milliseconds
auto_save_timer_id = None
current_file_path = None
current_encoding = "utf-8"
line_numbers_enabled = True

class LineNumberCanvas(tk.Canvas):
    def __init__(self, *args, **kwargs):
        tk.Canvas.__init__(self, *args, **kwargs)
        self.text_widget = None
        self.font = None
        self.bg = "#f0f0f0"
        self.fg = "#666666"
        self.configure(bg=self.bg, highlightthickness=0)
    
    def attach(self, text_widget, font_obj):
        self.text_widget = text_widget
        self.font = font_obj
    
    def redraw(self, *args):
        if not self.text_widget or not self.font:
            return
        
        # Clear all existing line numbers
        self.delete("all")
        
        try:
            # Get the text widget height
            text_height = self.text_widget.winfo_height()
            if text_height <= 1:
                # Widget not yet mapped, try again later
                return
            
            # Get line height
            line_height = self.font.metrics("linespace")
            
            # Get total number of lines
            total_lines = int(self.text_widget.index("end-1c").split(".")[0])
            
            # Get the current yview to understand scrolling
            yview = self.text_widget.yview()
            scroll_start = yview[0]
            scroll_end = yview[1]
            
            # Calculate the visible range of lines
            # First, estimate how many lines fit in the visible area
            lines_visible = text_height // line_height + 2
            
            # Calculate the starting line based on scroll position
            # This is an estimate, we'll refine it below
            start_line_estimate = int(total_lines * scroll_start)
            start_line_estimate = max(1, start_line_estimate)
            
            # Now let's find the actual first visible line
            # We'll check from the estimate and go backward/forward
            first_visible_line = 1
            
            # Try to find the line at the top of the visible area
            try:
                # Get the index at the top-left corner
                top_index = self.text_widget.index("@0,0")
                first_visible_line = int(top_index.split(".")[0])
            except:
                first_visible_line = 1
            
            # Now let's draw line numbers for visible lines
            # We'll draw from first_visible_line to first_visible_line + lines_visible
            # But we need to make sure we don't exceed total_lines
            
            for i in range(lines_visible + 5):
                line_num = first_visible_line + i
                if line_num > total_lines:
                    break
                
                # Try to get the dlineinfo for this line
                # Note: dlineinfo only works for visible lines
                try:
                    line_info = self.text_widget.dlineinfo(f"{line_num}.0")
                    
                    if line_info:
                        # Line is visible, draw it at its actual y position
                        y = line_info[1]
                        
                        # Check if y is within visible area
                        if y > -line_height and y < text_height + line_height:
                            self.create_text(
                                self.winfo_width() - 8,
                                y,
                                anchor=tk.NE,
                                text=str(line_num),
                                font=self.font,
                                fill=self.fg
                            )
                    else:
                        # Line not visible, estimate position
                        # This can happen if we're scrolling and line is just out of view
                        pass
                except Exception:
                    continue
            
            # If no line numbers were drawn (e.g., at startup), draw lines 1 to N
            drawn_count = len(self.find_all())
            if drawn_count == 0 and total_lines > 0:
                for line_num in range(1, min(total_lines + 1, lines_visible + 5)):
                    y = (line_num - 1) * line_height
                    if y < text_height + line_height:
                        self.create_text(
                            self.winfo_width() - 8,
                            y,
                            anchor=tk.NE,
                            text=str(line_num),
                            font=self.font,
                            fill=self.fg
                        )
                        
        except Exception as e:
            # Fallback: simple line number drawing
            try:
                total_lines = int(self.text_widget.index("end-1c").split(".")[0])
                line_height = self.font.metrics("linespace")
                text_height = self.text_widget.winfo_height()
                lines_visible = text_height // line_height + 2
                
                for line_num in range(1, min(total_lines + 1, lines_visible + 2)):
                    y = (line_num - 1) * line_height
                    self.create_text(
                        self.winfo_width() - 8,
                        y,
                        anchor=tk.NE,
                        text=str(line_num),
                        font=self.font,
                        fill=self.fg
                    )
            except Exception:
                pass

def toggle_line_numbers():
    global line_numbers_enabled
    line_numbers_enabled = not line_numbers_enabled
    if line_numbers_enabled:
        line_number_canvas.pack(side=tk.LEFT, fill=tk.Y)
        messagebox.showinfo("Line Numbers", "Line numbers enabled.")
    else:
        line_number_canvas.pack_forget()
        messagebox.showinfo("Line Numbers", "Line numbers disabled.")
    
    # Redraw line numbers if enabled
    if line_numbers_enabled:
        app.update()
        line_number_canvas.redraw()

def remove_empty_lines(text_area):
    try:
        # Get selected text or entire content
        if text_area.tag_ranges(tk.SEL):
            start = text_area.index(tk.SEL_FIRST)
            end = text_area.index(tk.SEL_LAST)
            content = text_area.get(start, end)
        else:
            start = "1.0"
            end = tk.END
            content = text_area.get(start, end)
        
        # Remove empty lines (lines that are whitespace-only)
        lines = content.split('\n')
        non_empty_lines = [line for line in lines if line.strip() != '']
        new_content = '\n'.join(non_empty_lines)
        
        # Replace the content
        text_area.delete(start, end)
        text_area.insert(start, new_content)
        
        messagebox.showinfo("Format", "Empty lines removed successfully!")
    except Exception as e:
        messagebox.showerror("Error", f"Could not remove empty lines: {e}")

def trim_whitespace(text_area):
    try:
        # Get selected text or entire content
        if text_area.tag_ranges(tk.SEL):
            start = text_area.index(tk.SEL_FIRST)
            end = text_area.index(tk.SEL_LAST)
            content = text_area.get(start, end)
        else:
            start = "1.0"
            end = tk.END
            content = text_area.get(start, end)
        
        # Trim leading/trailing whitespace from each line
        lines = content.split('\n')
        trimmed_lines = [line.strip() for line in lines]
        new_content = '\n'.join(trimmed_lines)
        
        # Replace the content
        text_area.delete(start, end)
        text_area.insert(start, new_content)
        
        messagebox.showinfo("Format", "Whitespace trimmed successfully!")
    except Exception as e:
        messagebox.showerror("Error", f"Could not trim whitespace: {e}")

def to_uppercase(text_area):
    try:
        # Get selected text or entire content
        if text_area.tag_ranges(tk.SEL):
            start = text_area.index(tk.SEL_FIRST)
            end = text_area.index(tk.SEL_LAST)
            content = text_area.get(start, end)
        else:
            start = "1.0"
            end = tk.END
            content = text_area.get(start, end)
        
        # Convert to uppercase
        new_content = content.upper()
        
        # Replace the content
        text_area.delete(start, end)
        text_area.insert(start, new_content)
        
        messagebox.showinfo("Format", "Converted to uppercase successfully!")
    except Exception as e:
        messagebox.showerror("Error", f"Could not convert to uppercase: {e}")

def to_lowercase(text_area):
    try:
        # Get selected text or entire content
        if text_area.tag_ranges(tk.SEL):
            start = text_area.index(tk.SEL_FIRST)
            end = text_area.index(tk.SEL_LAST)
            content = text_area.get(start, end)
        else:
            start = "1.0"
            end = tk.END
            content = text_area.get(start, end)
        
        # Convert to lowercase
        new_content = content.lower()
        
        # Replace the content
        text_area.delete(start, end)
        text_area.insert(start, new_content)
        
        messagebox.showinfo("Format", "Converted to lowercase successfully!")
    except Exception as e:
        messagebox.showerror("Error", f"Could not convert to lowercase: {e}")

def to_title_case(text_area):
    try:
        # Get selected text or entire content
        if text_area.tag_ranges(tk.SEL):
            start = text_area.index(tk.SEL_FIRST)
            end = text_area.index(tk.SEL_LAST)
            content = text_area.get(start, end)
        else:
            start = "1.0"
            end = tk.END
            content = text_area.get(start, end)
        
        # Convert to title case
        new_content = content.title()
        
        # Replace the content
        text_area.delete(start, end)
        text_area.insert(start, new_content)
        
        messagebox.showinfo("Format", "Converted to title case successfully!")
    except Exception as e:
        messagebox.showerror("Error", f"Could not convert to title case: {e}")

def swap_case(text_area):
    try:
        # Get selected text or entire content
        if text_area.tag_ranges(tk.SEL):
            start = text_area.index(tk.SEL_FIRST)
            end = text_area.index(tk.SEL_LAST)
            content = text_area.get(start, end)
        else:
            start = "1.0"
            end = tk.END
            content = text_area.get(start, end)
        
        # Swap case
        new_content = content.swapcase()
        
        # Replace the content
        text_area.delete(start, end)
        text_area.insert(start, new_content)
        
        messagebox.showinfo("Format", "Case swapped successfully!")
    except Exception as e:
        messagebox.showerror("Error", f"Could not swap case: {e}")

# Multi-select editing functions
def find_all_and_mark(text_area):
    search_text = simpledialog.askstring("Find All", "Enter text to find all occurrences:")
    if not search_text:
        return
    
    # Clear existing marks
    text_area.tag_remove("multi_select", "1.0", tk.END)
    
    # Configure the tag for multi-select highlighting
    text_area.tag_configure("multi_select", background="#ffff00", foreground="#000000")
    
    # Find all occurrences
    count = 0
    start_idx = "1.0"
    while True:
        start_idx = text_area.search(search_text, start_idx, tk.END, nocase=True)
        if not start_idx:
            break
        
        end_idx = f"{start_idx}+{len(search_text)}c"
        text_area.tag_add("multi_select", start_idx, end_idx)
        count += 1
        start_idx = end_idx
    
    if count > 0:
        messagebox.showinfo("Find All", f"Found {count} occurrence(s) of '{search_text}'.\nAll matches are highlighted in yellow.")
    else:
        messagebox.showinfo("Find All", f"No occurrences of '{search_text}' found.")

def replace_all_marked(text_area):
    # Check if there are any marked selections
    if not text_area.tag_ranges("multi_select"):
        messagebox.showinfo("Replace All Marked", "No marked selections found. Please use 'Find All and Mark' first.")
        return
    
    replace_text = simpledialog.askstring("Replace All Marked", "Enter text to replace with:")
    if replace_text is None:
        return
    
    # Get all marked ranges and replace them
    # We need to process from end to start to avoid index shifting issues
    ranges = text_area.tag_ranges("multi_select")
    if ranges:
        # Convert to list of (start, end) tuples
        range_list = []
        for i in range(0, len(ranges), 2):
            range_list.append((ranges[i], ranges[i+1]))
        
        # Sort in reverse order (from end to start)
        range_list.sort(key=lambda x: x[0], reverse=True)
        
        # Replace each range
        count = 0
        for start, end in range_list:
            text_area.delete(start, end)
            text_area.insert(start, replace_text)
            count += 1
        
        # Clear the marks
        text_area.tag_remove("multi_select", "1.0", tk.END)
        
        messagebox.showinfo("Replace All Marked", f"Replaced {count} occurrence(s).")

def clear_all_marks(text_area):
    text_area.tag_remove("multi_select", "1.0", tk.END)
    messagebox.showinfo("Clear Marks", "All marks have been cleared.")

# Encoding functions
def set_encoding_utf8():
    global current_encoding
    current_encoding = "utf-8"
    messagebox.showinfo("Encoding", "Encoding set to UTF-8.")

def set_encoding_gbk():
    global current_encoding
    current_encoding = "gbk"
    messagebox.showinfo("Encoding", "Encoding set to GBK.")

def set_encoding_ansi():
    global current_encoding
    # ANSI encoding in Python is typically 'mbcs' on Windows
    current_encoding = "mbcs"
    messagebox.showinfo("Encoding", "Encoding set to ANSI.")

def reload_with_encoding(text_area):
    global current_file_path, current_encoding
    if not current_file_path:
        messagebox.showinfo("Reload with Encoding", "No file is currently open.")
        return
    
    # Ask user to select encoding
    encoding_options = ["UTF-8", "GBK", "ANSI"]
    encoding_choice = simpledialog.askstring("Reload with Encoding", 
                                              "Enter encoding (UTF-8, GBK, ANSI):",
                                              initialvalue="UTF-8")
    
    if encoding_choice:
        encoding_choice = encoding_choice.upper().strip()
        if encoding_choice == "UTF-8":
            current_encoding = "utf-8"
        elif encoding_choice == "GBK":
            current_encoding = "gbk"
        elif encoding_choice == "ANSI":
            current_encoding = "mbcs"
        else:
            messagebox.showerror("Error", f"Unsupported encoding: {encoding_choice}")
            return
    
    try:
        with open(current_file_path, "rb") as file:
            raw_content = file.read()
        
        try:
            content = raw_content.decode(current_encoding)
        except (UnicodeDecodeError, UnicodeError):
            # If decoding fails, try with replacement
            content = raw_content.decode(current_encoding, errors="replace")
            messagebox.showwarning("Encoding Warning", 
                                   f"Some characters could not be decoded with {current_encoding}.\nShowing replacement characters.")
        
        text_area.delete(1.0, tk.END)
        text_area.insert(tk.END, content)
        
        # Update syntax highlighting
        add_syntax_highlighting(text_area, current_file_path)
        
        messagebox.showinfo("Reload with Encoding", 
                           f"File reloaded with {current_encoding} encoding.")
    except Exception as e:
        messagebox.showerror("Error", f"Could not reload file: {e}")

def enable_auto_save():
    global auto_save_enabled
    auto_save_enabled = True
    start_auto_save_timer()
    messagebox.showinfo("Auto Save", "Auto Save enabled.")

def disable_auto_save():
    global auto_save_enabled, auto_save_timer_id
    auto_save_enabled = False
    if auto_save_timer_id:
        app.after_cancel(auto_save_timer_id)
        auto_save_timer_id = None
    messagebox.showinfo("Auto Save", "Auto Save disabled.")

def set_auto_save_interval():
    global auto_save_interval
    interval = simpledialog.askinteger("Auto Save Interval", "Enter auto save interval in seconds:", initialvalue=60)
    if interval and interval > 0:
        auto_save_interval = interval * 1000  # Convert to milliseconds
        messagebox.showinfo("Auto Save Interval", f"Auto save interval set to {interval} seconds.")
        if auto_save_enabled:
            # Restart timer with new interval
            global auto_save_timer_id
            if auto_save_timer_id:
                app.after_cancel(auto_save_timer_id)
            start_auto_save_timer()

def start_auto_save_timer():
    global auto_save_timer_id
    if auto_save_enabled:
        auto_save_timer_id = app.after(auto_save_interval, auto_save)

def auto_save():
    global auto_save_timer_id
    if auto_save_enabled and current_file_path:
        try:
            content = text_area.get(1.0, tk.END)
            with open(current_file_path, "w", encoding=current_encoding) as file:
                file.write(content)
            print(f"Auto saved to {current_file_path}")
        except Exception as e:
            print(f"Auto save failed: {e}")
    # Schedule next auto save
    start_auto_save_timer()

def create_new_window():
    new_window = tk.Toplevel(app)
    new_window.title("Untitled - New Window")
    text_area = tk.Text(new_window, wrap="word", undo=True, font=current_font)
    text_area.pack(expand=True, fill="both", padx=2.5, pady=2.5)  # Added padding
    menu = tk.Menu(new_window)
    new_window.config(menu=menu)
    create_menus(menu, text_area)
    add_syntax_highlighting(text_area)
    highlight_current_line(text_area)

def create_menus(menu, text_area):
    file_menu = tk.Menu(menu, tearoff=False)
    menu.add_cascade(label="File", menu=file_menu)
    file_menu.add_command(label="New", command=create_new_window)
    file_menu.add_command(label="Open...", command=lambda: open_file(text_area))
    file_menu.add_command(label="Save", command=lambda: save_file(text_area))
    file_menu.add_command(label="Save As...", command=lambda: save_as_file(text_area))
    file_menu.add_separator()
    
    # Auto Save submenu
    auto_save_menu = tk.Menu(file_menu, tearoff=False)
    file_menu.add_cascade(label="Auto Save", menu=auto_save_menu)
    auto_save_menu.add_command(label="Enable Auto Save", command=enable_auto_save)
    auto_save_menu.add_command(label="Disable Auto Save", command=disable_auto_save)
    auto_save_menu.add_command(label="Set Interval...", command=set_auto_save_interval)
    
    file_menu.add_separator()
    file_menu.add_command(label="Exit", command=app.quit)

    edit_menu = tk.Menu(menu, tearoff=False)
    menu.add_cascade(label="Edit", menu=edit_menu)
    edit_menu.add_command(label="Undo", command=text_area.edit_undo)
    edit_menu.add_command(label="Redo", command=text_area.edit_redo)
    edit_menu.add_separator()
    edit_menu.add_command(label="Cut", command=lambda: cut_text(text_area))
    edit_menu.add_command(label="Copy", command=lambda: copy_text(text_area))
    edit_menu.add_command(label="Paste", command=lambda: paste_text(text_area))
    edit_menu.add_separator()
    edit_menu.add_command(label="Find and Replace", command=lambda: find_and_replace(text_area))
    edit_menu.add_separator()
    
    # Format submenu
    format_menu = tk.Menu(edit_menu, tearoff=False)
    edit_menu.add_cascade(label="Format", menu=format_menu)
    format_menu.add_command(label="Remove Empty Lines", command=lambda: remove_empty_lines(text_area))
    format_menu.add_command(label="Trim Whitespace", command=lambda: trim_whitespace(text_area))
    format_menu.add_separator()
    format_menu.add_command(label="To Uppercase", command=lambda: to_uppercase(text_area))
    format_menu.add_command(label="To Lowercase", command=lambda: to_lowercase(text_area))
    format_menu.add_command(label="To Title Case", command=lambda: to_title_case(text_area))
    format_menu.add_command(label="Swap Case", command=lambda: swap_case(text_area))
    
    # Multi-Select submenu
    multi_select_menu = tk.Menu(edit_menu, tearoff=False)
    edit_menu.add_cascade(label="Multi-Select", menu=multi_select_menu)
    multi_select_menu.add_command(label="Find All and Mark", command=lambda: find_all_and_mark(text_area))
    multi_select_menu.add_command(label="Replace All Marked", command=lambda: replace_all_marked(text_area))
    multi_select_menu.add_command(label="Clear All Marks", command=lambda: clear_all_marks(text_area))

    font_menu = tk.Menu(menu, tearoff=False)
    menu.add_cascade(label="Font", menu=font_menu)
    font_menu.add_command(label="Change Font Size", command=lambda: change_font_size(text_area))
    font_menu.add_command(label="Change Font Family", command=lambda: change_font_family(text_area))
    font_menu.add_command(label="Change Font Color", command=lambda: change_font_color(text_area))

    statistics_menu = tk.Menu(menu, tearoff=False)
    menu.add_cascade(label="Statistics", menu=statistics_menu)
    statistics_menu.add_command(label="Count Letters, Words, and Lines", command=lambda: count_statistics(text_area))

    view_menu = tk.Menu(menu, tearoff=False)
    menu.add_cascade(label="View", menu=view_menu)
    view_menu.add_command(label="Toggle Line Numbers", command=toggle_line_numbers)

    encoding_menu = tk.Menu(menu, tearoff=False)
    menu.add_cascade(label="Encoding", menu=encoding_menu)
    encoding_menu.add_command(label="Set UTF-8", command=set_encoding_utf8)
    encoding_menu.add_command(label="Set GBK", command=set_encoding_gbk)
    encoding_menu.add_command(label="Set ANSI", command=set_encoding_ansi)
    encoding_menu.add_separator()
    encoding_menu.add_command(label="Reload with Encoding...", command=lambda: reload_with_encoding(text_area))

    about_menu = tk.Menu(menu, tearoff=False)
    menu.add_cascade(label="About", menu=about_menu)
    about_menu.add_command(label="About App", command=show_about)

def open_file(text_area):
    global current_file_path
    file_path = filedialog.askopenfilename(filetypes=[
        ("Text Files", "*.txt"),
        ("Markdown Files", "*.md"),
        ("Python Files", "*.py"),
        ("JSON Files", "*.json"),
        ("CSV Files", "*.csv"),
        ("All Files", "*.*")
    ])
    if file_path:
        try:
            # Try to detect encoding first
            with open(file_path, "rb") as file:
                raw_content = file.read()
            
            # Try common encodings
            encodings_to_try = ["utf-8", "gbk", "latin-1"]
            content = None
            used_encoding = None
            
            for enc in encodings_to_try:
                try:
                    content = raw_content.decode(enc)
                    used_encoding = enc
                    break
                except (UnicodeDecodeError, UnicodeError):
                    continue
            
            if content is None:
                content = raw_content.decode("latin-1", errors="replace")
                used_encoding = "latin-1"
            
            text_area.delete(1.0, tk.END)
            text_area.insert(tk.END, content)
            current_file_path = file_path
            
            # Update window title
            app.title(f"{os.path.basename(file_path)} - Enhanced Text Editor")
            
            # Update syntax highlighting based on file extension
            add_syntax_highlighting(text_area, file_path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open file: {e}")

def save_file(text_area, save_as=False):
    global current_file_path, current_encoding
    if not current_file_path or save_as:
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[
                ("Text Files", "*.txt"),
                ("Markdown Files", "*.md"),
                ("Python Files", "*.py"),
                ("JSON Files", "*.json"),
                ("CSV Files", "*.csv"),
                ("All Files", "*.*")
            ]
        )
        if not file_path:
            return
        current_file_path = file_path
    
    try:
        content = text_area.get(1.0, tk.END)
        with open(current_file_path, "w", encoding=current_encoding) as file:
            file.write(content)
        
        # Update window title
        app.title(f"{os.path.basename(current_file_path)} - Enhanced Text Editor")
        messagebox.showinfo("Save", "File saved successfully!")
    except Exception as e:
        messagebox.showerror("Error", f"Could not save file: {e}")

def save_as_file(text_area):
    save_file(text_area, save_as=True)

def cut_text(text_area):
    text_area.event_generate("<<Cut>>")

def copy_text(text_area):
    text_area.event_generate("<<Copy>>")

def paste_text(text_area):
    text_area.event_generate("<<Paste>>")

def find_and_replace(text_area):
    find_text = simpledialog.askstring("Find", "Enter text to find:")
    replace_text = simpledialog.askstring("Replace", "Enter text to replace with:")
    if find_text and replace_text:
        content = text_area.get(1.0, tk.END)
        new_content = content.replace(find_text, replace_text)
        text_area.delete(1.0, tk.END)
        text_area.insert(tk.END, new_content)
        messagebox.showinfo("Find and Replace", f"Replaced all occurrences of '{find_text}' with '{replace_text}'.")

def change_font_size(text_area):
    size = simpledialog.askinteger("Font Size", "Enter font size:")
    if size:
        current_font.configure(size=size)
        text_area.configure(font=current_font)

def change_font_family(text_area):
    family = simpledialog.askstring("Font Family", "Enter font family (e.g., Arial, Courier):")
    if family:
        current_font.configure(family=family)
        text_area.configure(font=current_font)

def change_font_color(text_area):
    color = colorchooser.askcolor()[1]
    if color:
        text_area.configure(fg=color)

def add_syntax_highlighting(text_area, file_path=None):
    # Clear existing tags
    for tag in text_area.tag_names():
        text_area.tag_delete(tag)
    
    # Default keywords for Python
    keywords = ["def", "class", "if", "else", "try", "except", "import", "from", "return", "for", "while", "elif", "with", "as", "lambda", "yield", "raise", "break", "continue", "pass", "global", "nonlocal", "assert", "del", "in", "is", "not", "and", "or", "True", "False", "None", "print", "input", "len", "range", "str", "int", "float", "list", "dict", "tuple", "set", "bool"]
    
    # Markdown keywords
    markdown_keywords = ["#", "##", "###", "####", "#####", "######", "*", "**", "***", "_", "__", "___", "`", "```", "~", "~~", "|", "-", "=", ">", "<", "[", "]", "(", ")", "!", ":"]
    
    # JSON keywords
    json_keywords = ["true", "false", "null", "string", "number", "object", "array"]
    
    # Determine file type
    if file_path:
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".md":
            keywords = markdown_keywords
        elif ext == ".json":
            keywords = json_keywords
        elif ext == ".py":
            # Keep Python keywords
            pass
    
    highlight_color = "#ff8800"
    text_area.tag_configure("keyword", foreground=highlight_color)
    
    # String highlighting
    text_area.tag_configure("string", foreground="#008800")
    
    # Comment highlighting
    text_area.tag_configure("comment", foreground="#888888")

    def highlight_keywords(event=None):
        # Clear all tags first
        for tag in ["keyword", "string", "comment"]:
            text_area.tag_remove(tag, "1.0", tk.END)
        
        content = text_area.get("1.0", tk.END)
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            # Highlight comments (Python style)
            comment_start = line.find('#')
            if comment_start != -1:
                # Check if it's inside a string (simple check)
                before_comment = line[:comment_start]
                if before_comment.count('"') % 2 == 0 and before_comment.count("'") % 2 == 0:
                    text_area.tag_add("comment", f"{line_num}.{comment_start}", f"{line_num}.end")
            
            # Highlight strings
            # Simple string highlighting (doesn't handle escaped quotes)
            for quote_char in ['"', "'"]:
                in_string = False
                string_start = 0
                for i, char in enumerate(line):
                    if char == quote_char:
                        if not in_string:
                            in_string = True
                            string_start = i
                        else:
                            in_string = False
                            text_area.tag_add("string", f"{line_num}.{string_start}", f"{line_num}.{i+1}")
        
        # Highlight keywords
        for word in keywords:
            start_idx = "1.0"
            while True:
                # For special characters like #, *, etc., we need different matching
                if word in ["#", "*", "_", "`", "~", "|", "-", "=", ">", "<", "[", "]", "(", ")", "!", ":"]:
                    start_idx = text_area.search(word, start_idx, tk.END)
                else:
                    start_idx = text_area.search(r"\b" + word + r"\b", start_idx, tk.END, regexp=True)
                
                if not start_idx:
                    break
                end_idx = f"{start_idx}+{len(word)}c"
                # Don't highlight if it's inside a string or comment
                if not text_area.tag_names(start_idx):
                    text_area.tag_add("keyword", start_idx, end_idx)
                start_idx = end_idx

    text_area.bind("<KeyRelease>", highlight_keywords)
    # Initial highlight
    highlight_keywords()

def highlight_current_line(text_area):
    text_area.tag_configure("current_line", background="#e8e8e8")

    def update_current_line(event=None):
        text_area.tag_remove("current_line", "1.0", tk.END)
        current_line = text_area.index("insert").split(".")[0]
        text_area.tag_add("current_line", f"{current_line}.0", f"{current_line}.end")

    text_area.bind("<KeyRelease>", update_current_line)
    text_area.bind("<ButtonRelease-1>", update_current_line)

def count_statistics(text_area):
    content = text_area.get(1.0, tk.END)
    letter_count = len([char for char in content if char.isalpha()])
    word_count = len([word for word in content.split() if word.strip()])
    line_count = content.count('\n')

    messagebox.showinfo("Statistics", f"Letters: {letter_count}\nWords: {word_count}\nLines: {line_count}")

def show_about():
    messagebox.showinfo("About App", "Enhanced Text Editor\nDeveloped by Amir Mohammad Safari\n\n\nVersion 1.0.8\n")

app = tk.Tk()
app.title("Enhanced Text Editor")

current_font = font.Font(family="Helvetica", size=12)

# Create main frame to hold line numbers and text area
main_frame = tk.Frame(app)
main_frame.pack(expand=True, fill="both")

# Create scrollbar that will be shared
scrollbar = tk.Scrollbar(main_frame)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

# Create line number canvas
line_number_canvas = LineNumberCanvas(main_frame, width=50)
line_number_canvas.pack(side=tk.LEFT, fill=tk.Y)

# Create text area
text_area = tk.Text(main_frame, wrap="word", undo=True, font=current_font, yscrollcommand=scrollbar.set)
text_area.pack(side=tk.RIGHT, expand=True, fill="both", padx=2.5, pady=2.5)

# Custom scroll function to update both text and line numbers
def on_scroll(*args):
    # Get the current view position
    text_area.yview(*args)
    # Update line numbers immediately
    update_line_numbers()

scrollbar.config(command=on_scroll)

# Attach line number canvas to text area
line_number_canvas.attach(text_area, current_font)

# Function to update line numbers
def update_line_numbers(event=None):
    if line_numbers_enabled:
        line_number_canvas.redraw()

# Bind all relevant events to update line numbers
# Use add=True to append to existing bindings
text_area.bind("<KeyRelease>", update_line_numbers, add=True)
text_area.bind("<KeyPress>", update_line_numbers, add=True)
text_area.bind("<Button-1>", update_line_numbers, add=True)
text_area.bind("<ButtonRelease-1>", update_line_numbers, add=True)
text_area.bind("<B1-Motion>", update_line_numbers, add=True)
text_area.bind("<Configure>", update_line_numbers, add=True)
text_area.bind("<MouseWheel>", update_line_numbers, add=True)
text_area.bind("<<Selection>>", update_line_numbers, add=True)
text_area.bind("<<Modified>>", update_line_numbers, add=True)

# Also bind to focus events
text_area.bind("<FocusIn>", update_line_numbers, add=True)
text_area.bind("<FocusOut>", update_line_numbers, add=True)

# Force update after window is mapped
def force_update():
    app.update()
    update_line_numbers()

app.after(100, force_update)
app.after(500, force_update)

menu = tk.Menu(app)
app.config(menu=menu)
create_menus(menu, text_area)
add_syntax_highlighting(text_area)
highlight_current_line(text_area)

app.mainloop()
