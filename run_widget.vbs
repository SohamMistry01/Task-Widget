Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
strPath = fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = strPath
WshShell.Run Chr(34) & strPath & "\venv\pythonw.exe" & Chr(34) & " " & Chr(34) & strPath & "\main.py" & Chr(34), 0, False

