@echo off
rem Warcraft III: Reign of Chaos. With -classic the game stores "Preferred Game
rem Version" = 0 (RoC) in the registry, and every later start without -classic
rem would open RoC too: there is no switch back to The Frozen Throne. Put the
rem value back to 1 (TFT) when the game exits. A batch file waits for the game.
"%~dp0Warcraft III.exe" -classic %*
reg add "HKCU\Software\Blizzard Entertainment\Warcraft III" /v "Preferred Game Version" /t REG_DWORD /d 1 /f >nul
