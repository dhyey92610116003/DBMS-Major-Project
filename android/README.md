# 📱 Android APK & Mobile Setup Guide

This guide explains how to install and run the **Luxe Aura Salon Management** software on any Android smartphone.

---

## ⚡ Method 1: Instant PWA Mobile App (Zero Build Tools Required - Recommended)

The software is built with **Progressive Web App (PWA)** technology, allowing you to install it directly on your Android phone as a native application in 10 seconds:

1. **Connect to Wi-Fi**: Make sure your phone is connected to the same Wi-Fi network as the computer running the server.
2. **Scan or Open Link**:
   - Open Chrome / Samsung Internet on your phone.
   - Scan the QR code from the top **"Phone App"** button on the website, or type:
     ```
     http://<YOUR-COMPUTER-IP>:5000
     ```
     *(e.g., `http://192.168.1.34:5000`)*
3. **Tap "Install App"**:
   - In Chrome, tap the top-right menu **(⋮)** and tap **"Install App"** (or **"Add to Home Screen"**).
4. **Done!** The app icon is now on your phone's Home Screen and App Drawer. It opens in fullscreen mode with splash screen, just like any Google Play Store app!

---

## 📦 Method 2: Generate Standalone `.apk` File (Android Studio / Cloud Builder)

If you need a standalone `.apk` installer file to distribute or install via APK:

### Option A: Free 1-Click Online APK Builder (No Android Studio needed)
1. Go to [PWABuilder.com](https://www.pwabuilder.com/) or [WebIntoApp.com](https://www.webintoapp.com/).
2. Enter your salon URL (e.g., your hosted domain or local network URL).
3. Click **"Package for Android"** → Download the `.apk` file.
4. Transfer the `.apk` file to your Android phone and tap **Install**.

### Option B: Native Android Studio Webview Project
The files in this `android/` directory (`MainActivity.java`, `AndroidManifest.xml`, `build.gradle`) provide a complete Android Studio Webview wrapper.

1. Open Android Studio → **Open existing project** (point to this `android/` folder).
2. Update the URL in `MainActivity.java` with your server IP address or domain.
3. Click **Build → Build APK(s)**.
4. Android Studio will generate the output APK file in `app/build/outputs/apk/debug/app-debug.apk`.
