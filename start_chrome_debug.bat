@echo off
echo Starting Chrome with Remote Debugging...
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222
echo Chrome started on port 9222
echo You can now run the bot.
pause
