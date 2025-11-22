# Projection Output Setup Guide

This guide explains how to set up the Worship Lyrics AI system for projection output with multiple views.

## Available Views

The system provides four distinct views that can be opened in separate windows:

### 1. **Control Panel** (`/control`)
- Main operator interface
- Start/stop listening controls
- Manual song selection
- Quick access to all other views
- **Use this window on:** Operator's main screen

### 2. **Preview Output** (`/preview`)
- Shows exactly what will be displayed on the projector
- Preview before sending to projection
- Fullscreen capable (F11 or button)
- **Use this window on:** Operator's secondary monitor or preview screen

### 3. **Presentation Mode** (`/presentation`)
- Fullscreen presentation display
- Clean, distraction-free lyrics
- Auto-enters fullscreen (optional)
- **Use this window on:** Projector/secondary display (extended desktop)

### 4. **AI Monitoring** (`/monitoring`)
- Detailed AI detection dashboard
- Live transcription display
- Confidence scores and match details
- Detection history
- Audio level monitoring
- **Use this window on:** Operator's monitoring screen

## Multi-Window Setup for Projection

### Step 1: Extend Your Desktop

1. Connect your projector or second display
2. Windows: Right-click desktop → Display Settings → Extend displays
3. Mac: System Preferences → Displays → Arrangement → Extend displays
4. Position displays to match your physical setup

### Step 2: Open Multiple Views

1. **Start the application:**
   ```bash
   # Terminal 1 - Backend
   cd backend
   python app.py

   # Terminal 2 - Frontend
   cd frontend
   npm start
   ```

2. **Open Control Panel** (default): http://localhost:3000/control
   - This is your main control interface
   - Keep this on your primary monitor

3. **Open Preview Output** (new tab/window): http://localhost:3000/preview
   - Click "Preview Output" button in Control Panel header
   - Or manually open: http://localhost:3000/preview
   - Drag this window to your preview/secondary monitor
   - This shows what will be projected

4. **Open Presentation Mode** (new tab/window): http://localhost:3000/presentation
   - Click "Presentation Mode" button in Control Panel header
   - Or manually open: http://localhost:3000/presentation
   - Drag this window to your projector/second display
   - Press F11 for fullscreen
   - This is what the audience sees

5. **Open AI Monitoring** (optional, new tab/window): http://localhost:3000/monitoring
   - Click "AI Monitoring" button in Control Panel header
   - Or manually open: http://localhost:3000/monitoring
   - Keep on operator's screen for detailed status

### Step 3: Position Windows on Correct Displays

**Primary Display (Operator's Main Screen):**
- Control Panel (main interface)
- AI Monitoring (optional, for detailed status)

**Secondary Display / Preview Screen:**
- Preview Output (shows exactly what will be projected)

**Projector / Audience Display:**
- Presentation Mode (fullscreen, audience sees this)

## Using the System

### Workflow

1. **Setup (Before Service):**
   - Open all views in separate windows
   - Position windows on correct displays
   - Verify Preview Output matches what you want
   - Put Presentation Mode in fullscreen on projector

2. **During Service:**
   - Use Control Panel to start/stop listening
   - Monitor AI detection in AI Monitoring view
   - Verify output in Preview Output window
   - Presentation Mode automatically updates for audience

3. **Switching Songs:**
   - AI automatically detects and switches
   - Or use manual selection in Control Panel
   - Preview Output updates instantly
   - Presentation Mode follows automatically

### Keyboard Shortcuts

- **F11** - Toggle fullscreen (works in Preview Output and Presentation Mode)
- **Ctrl/Cmd + Tab** - Switch between windows

## View Details

### Preview Output Features

- Shows exactly what will be projected
- Updates in real-time
- Fullscreen button for testing
- Helpful info overlay (can be hidden)
- Confidence indicator (hidden in fullscreen)

### Presentation Mode Features

- Full-screen display for projector
- Large, readable fonts
- Clean aesthetic (no distractions)
- Smooth transitions between sections
- Auto-updates as AI detects songs
- Press F11 for fullscreen
- All UI elements hidden in fullscreen

### AI Monitoring Features

- Real-time detection status
- Audio input level meter
- Live transcription display
- Confidence scores with visual indicators
- Current detection details
- Detection history (last 10)
- System information

### Control Panel Features

- Start/Stop listening controls
- Current song display
- Manual song selection
- Song library browser
- Quick access to all views
- Status indicators

## Tips for Best Results

1. **Use Preview Output** to verify what will be shown before it goes to projector
2. **Keep AI Monitoring open** to see detection confidence and troubleshoot
3. **Fullscreen Presentation Mode** on projector for clean display
4. **Use extended desktop** rather than duplicate for independent control
5. **Test before service** - ensure all windows are positioned correctly

## Troubleshooting

### Preview doesn't match Presentation
- Both views pull from same API endpoint
- Check network connection to backend
- Verify both windows are polling (should update every 500ms)

### Can't see all views
- Open each view in separate browser window (not tabs)
- Drag windows to different displays
- Use Windows Snap or Mac Split View for organization

### Presentation Mode not fullscreen
- Press F11 for fullscreen
- Or drag window to projector and maximize
- Check display settings are extended (not duplicate)

### Multiple windows confusing
- Use window management: Windows Snap, Mac Mission Control
- Rename browser windows (some browsers support this)
- Use different browser profiles for different views

## Recommended Setup

### Minimal Setup (2 Displays)
- **Primary Display:** Control Panel + AI Monitoring (side by side)
- **Secondary Display/Projector:** Presentation Mode (fullscreen)

### Recommended Setup (3 Displays)
- **Primary Display:** Control Panel
- **Secondary Display:** Preview Output (for operator to see what's being sent)
- **Projector:** Presentation Mode (fullscreen, what audience sees)
- **Optional:** AI Monitoring on primary or secondary

### Advanced Setup (4+ Displays)
- **Primary Display 1:** Control Panel
- **Primary Display 2:** AI Monitoring
- **Secondary Display:** Preview Output
- **Projector:** Presentation Mode (fullscreen)

## Display Configuration

### Windows Display Settings
1. Right-click desktop → Display Settings
2. Identify displays (click "Identify" button)
3. Arrange displays to match physical layout
4. Set resolution appropriate for projector (usually 1920x1080 or native)

### Projector Settings
- Use extended desktop mode (not duplicate/mirror)
- Set projector as secondary or extended display
- Match resolution between projector and display
- Test fullscreen before service

## Security Notes

- All views connect to same backend API (localhost:5000)
- No authentication required (local use only)
- For network deployment, add authentication
- Views can be opened on different computers if backend is accessible

