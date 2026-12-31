"""Optional local desktop UI. Run python -m lotlint.gui.

Tk is bundled with many Python distributions, not part of the validator's
runtime requirements. All input is processed on the user's own computer.
"""
from __future__ import annotations

from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from zipfile import BadZipFile

from .local import make_report, save_report, validate_file


def parse_options(header: str, end: str, delimiter: str, sheet: str,
                  title_columns: str, currency: str) -> dict:
    """Translate the GUI controls into the shared validation API."""
    try:
        first = int(header.strip())
        last = int(end.strip()) if end.strip() else None
    except ValueError as exc:
        raise ValueError("Header and end rows must be whole numbers.") from exc
    if first < 1 or (last is not None and last <= first):
        raise ValueError("Require 1 <= header row < end row.")
    return dict(header_row=first, end_row=last,
                delimiter={"Comma": ",", "Semicolon": ";", "Tab": "\t"}[delimiter],
                sheet=sheet.strip() or None,
                title_columns=tuple(x.strip() for x in title_columns.split("|") if x.strip()),
                default_currency=currency.strip() or None)


def main() -> int:
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
    except ImportError:
        print("Desktop interface requires Tk. Use the CLI, or install Python with Tk support.")
        return 2
    try:
        root = tk.Tk()
    except tk.TclError:
        print("Cannot open desktop interface: no graphical desktop available. Use the CLI.")
        return 2
    root.title("LotLint • Auction catalogue checker")
    root.geometry("980x660")
    root.minsize(760, 520)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    frame = ttk.Frame(root, padding=18)
    frame.grid(sticky="nsew")
    frame.columnconfigure(1, weight=1)
    frame.rowconfigure(11, weight=1)
    ttk.Label(frame, text="LotLint", font=("TkDefaultFont", 20, "bold")).grid(row=0, column=0, columnspan=3, sticky="w")
    ttk.Label(frame, text="Check CSV or Excel locally. Your file is not uploaded or changed.").grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 10))
    file_var, header, end, delimiter, sheet, titles, currency = (
        tk.StringVar(value=value) for value in ("", "1", "", "Comma", "", "", ""))
    status = tk.StringVar(value="Choose a catalogue and check it, or try the sample files in examples/.")
    report: dict | None = None
    result_queue: Queue = Queue()
    editable = []

    def choose_file():
        selected = filedialog.askopenfilename(filetypes=[("CSV and Excel", "*.csv *.xlsx"), ("CSV", "*.csv"), ("Excel", "*.xlsx")])
        if selected:
            file_var.set(selected)
            reset_result()

    def reset_result():
        nonlocal report
        report = None
        save_button.configure(state="disabled")
        children = tree.get_children()
        if children:
            tree.delete(*children)

    def field(row, label, variable):
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=3, padx=(0,12))
        entry = ttk.Entry(frame, textvariable=variable)
        entry.grid(row=row, column=1, columnspan=2, sticky="ew", pady=3)
        editable.append((entry, "normal"))
        return entry

    ttk.Label(frame, text="Catalogue file").grid(row=2, column=0, sticky="w")
    file_entry = ttk.Entry(frame, textvariable=file_var)
    file_entry.grid(row=2, column=1, sticky="ew", padx=(0,6))
    editable.append((file_entry, "normal"))
    browse = ttk.Button(frame, text="Browse…", command=choose_file)
    browse.grid(row=2, column=2)
    field(3, "Header row", header)
    field(4, "Last lot row (optional)", end)
    ttk.Label(frame, text="CSV delimiter").grid(row=5, column=0, sticky="w")
    combo = ttk.Combobox(frame, textvariable=delimiter, values=("Comma","Semicolon","Tab"), state="readonly")
    combo.grid(row=5, column=1, columnspan=2, sticky="ew", pady=3)
    editable.append((combo, "readonly"))
    field(6, "Excel sheet (optional)", sheet)
    field(7, "Title columns (optional, separate with |)", titles)
    field(8, "Default currency (optional)", currency)

    def poll_result():
        nonlocal report
        try:
            success, result = result_queue.get_nowait()
        except Empty:
            root.after(80, poll_result)
            return
        check_button.configure(state="normal")
        browse.configure(state="normal")
        for widget, original_state in editable:
            widget.configure(state=original_state)
        if not success:
            status.set("Could not read catalogue. Check file type and settings.")
            messagebox.showerror("Cannot validate", result)
            return
        report = result
        status.set(f"Rows: {report['rows']:,}  |  Errors: {report['errors']:,}  |  Warnings: {report['warnings']:,}")
        # Keep the visual table responsive with very large reports; full JSON remains available.
        for issue in report["issues"][:2000]:
            tree.insert("", "end", values=(issue["line"], issue["severity"], issue["code"], issue["message"]))
        if len(report["issues"]) > 2000:
            status.set(status.get() + " • Showing first 2,000; save JSON for all issues.")
        save_button.configure(state="normal")

    def run_check():
        if not file_var.get().strip():
            messagebox.showwarning("Choose a file", "Select a UTF-8 CSV or XLSX file.")
            return
        try:
            settings = parse_options(header.get(), end.get(), delimiter.get(), sheet.get(), titles.get(), currency.get())
            path = Path(file_var.get().strip())
        except (ValueError, KeyError) as exc:
            messagebox.showerror("Check the settings", str(exc))
            return
        reset_result()
        check_button.configure(state="disabled")
        browse.configure(state="disabled")
        for widget, _ in editable:
            widget.configure(state="disabled")
        status.set("Checking locally…")

        def process():
            try:
                rows, issues = validate_file(path, **settings)
                result_queue.put((True, make_report(rows, issues)))
            except (OSError, UnicodeError, BadZipFile, ValueError, KeyError, RuntimeError) as exc:
                # Error dialog is local to the device. Never embed this text in a shareable report.
                result_queue.put((False, str(exc)))
            except Exception:
                result_queue.put((False, "Unexpected validation problem. Please report a synthetic example."))

        Thread(target=process, daemon=True).start()
        root.after(80, poll_result)

    def export():
        if report is None:
            return
        selected = filedialog.asksaveasfilename(title="Save diagnostic report (new file)",
                                               initialfile="lotlint-report.json", defaultextension=".json",
                                               filetypes=[("JSON", "*.json")])
        if not selected:
            return
        try:
            save_report(Path(selected), report)
        except FileExistsError:
            messagebox.showwarning("File already exists", "Choose a new filename. LotLint never overwrites reports.")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Cannot save report", str(exc))
        else:
            messagebox.showinfo("Report saved", "Review diagnostics for confidentiality before sharing.")

    actions = ttk.Frame(frame)
    actions.grid(row=9, column=0, columnspan=3, sticky="ew", pady=(10, 8))
    check_button = ttk.Button(actions, text="Check catalogue", command=run_check)
    check_button.pack(side="left", padx=(0,8))
    save_button = ttk.Button(actions, text="Save JSON report…", command=export, state="disabled")
    save_button.pack(side="left")
    ttk.Label(frame, textvariable=status, wraplength=900).grid(row=10, column=0, columnspan=3, sticky="w", pady=(0,8))
    table = ttk.Frame(frame)
    table.grid(row=11, column=0, columnspan=3, sticky="nsew")
    table.columnconfigure(0, weight=1)
    table.rowconfigure(0, weight=1)
    tree = ttk.Treeview(table, columns=("row","severity","code","message"), show="headings")
    for col, label, width in [("row","Row",60),("severity","Severity",85),("code","Code",175),("message","Message",470)]:
        tree.heading(col, text=label)
        tree.column(col, width=width, minwidth=width if col!="message" else 200, stretch=col=="message")
    vscroll = ttk.Scrollbar(table, orient="vertical", command=tree.yview)
    hscroll = ttk.Scrollbar(table, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vscroll.set, xscrollcommand=hscroll.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vscroll.grid(row=0, column=1, sticky="ns")
    hscroll.grid(row=1, column=0, sticky="ew")
    def settings_changed(*_):
        if report is not None:
            reset_result()
            status.set("Settings changed. Check the catalogue again.")

    for variable in (file_var, header, end, delimiter, sheet, titles, currency):
        variable.trace_add("write", settings_changed)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
