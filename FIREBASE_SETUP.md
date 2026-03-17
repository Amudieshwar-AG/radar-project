# Firebase Setup Guide for Stroke Detection Project

## Step 1: Create a Firebase Project

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Click "Add project"
3. Enter project name: `stroke-detection-app`
4. Follow the setup wizard

## Step 2: Register Your Web App

1. In Firebase Console, click the web icon `</>`
2. Register app name: `Stroke Detection Web App`
3. Copy the Firebase configuration

## Step 3: Enable Firebase Services

### Firestore Database
1. Go to **Build** → **Firestore Database**
2. Click "Create database"
3. Start in **test mode** (for development)
4. Choose a location (closest to your users)

### Firebase Storage
1. Go to **Build** → **Storage**
2. Click "Get started"
3. Start in **test mode** (for development)
4. Storage will be used to store brain scan images

### Authentication (Optional)
1. Go to **Build** → **Authentication**
2. Click "Get started"
3. Enable **Anonymous** sign-in for testing
4. Or enable **Email/Password** for user accounts

## Step 4: Configure Your App

1. Create a `.env` file in your project root:
   ```bash
   cp .env.example .env
   ```

2. Add your Firebase credentials to `.env`:
   ```env
   VITE_FIREBASE_API_KEY=AIzaSyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
   VITE_FIREBASE_AUTH_DOMAIN=your-project-id.firebaseapp.com
   VITE_FIREBASE_PROJECT_ID=your-project-id
   VITE_FIREBASE_STORAGE_BUCKET=your-project-id.appspot.com
   VITE_FIREBASE_MESSAGING_SENDER_ID=123456789012
   VITE_FIREBASE_APP_ID=1:123456789012:web:abcdef123456
   VITE_FIREBASE_MEASUREMENT_ID=G-XXXXXXXXXX
   ```

3. Restart your development server:
   ```bash
   npm run dev
   ```

## Step 5: Set Firestore Security Rules

In Firebase Console → Firestore Database → Rules:

```javascript
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    // Allow read/write to scans collection
    match /scans/{scanId} {
      allow read, write: if true; // For development
      // For production, add authentication:
      // allow read, write: if request.auth != null;
    }
  }
}
```

## Step 6: Set Storage Security Rules

In Firebase Console → Storage → Rules:

```javascript
rules_version = '2';
service firebase.storage {
  match /b/{bucket}/o {
    match /scans/{allPaths=**} {
      allow read, write: if true; // For development
      // For production, add authentication and file validation:
      // allow read, write: if request.auth != null 
      //   && request.resource.size < 5 * 1024 * 1024
      //   && request.resource.contentType.matches('image/.*');
    }
  }
}
```

## Step 7: Test the Integration

1. Upload a brain scan image
2. Click "Analyze Scan"
3. After analysis, click "Save Results to Database"
4. Check Firebase Console:
   - **Firestore**: See the analysis data in `scans` collection
   - **Storage**: See the uploaded image in `scans` folder

## Database Structure

### Scans Collection (`scans`)
```json
{
  "fileName": "brain_scan_001.jpg",
  "imageUrl": "https://firebasestorage.googleapis.com/...",
  "uploadedAt": "2026-01-30T10:30:00.000Z",
  "userId": "anonymous",
  "analysisResult": {
    "hasStroke": true,
    "confidence": 87.5,
    "strokeType": "Ischemic Stroke (High Probability)",
    "accuracy": 92.5
  }
}
```

## Production Considerations

1. **Enable Authentication**: Require users to sign in
2. **Secure Rules**: Update security rules to require authentication
3. **File Size Limits**: Add validation for image uploads (max 5MB)
4. **Rate Limiting**: Implement rate limiting to prevent abuse
5. **Environment Variables**: Never commit `.env` file to version control
6. **Monitoring**: Enable Firebase Analytics and Performance Monitoring

## Troubleshooting

### Error: "Firebase: Firebase App named '[DEFAULT]' already exists"
- Clear browser cache or reload the page

### Error: "Missing or insufficient permissions"
- Check Firestore and Storage security rules
- Ensure rules are in test mode for development

### Error: "Failed to upload image to storage"
- Verify Storage is enabled in Firebase Console
- Check storage security rules
- Ensure internet connection is stable

## Additional Resources

- [Firebase Documentation](https://firebase.google.com/docs)
- [Firestore Guides](https://firebase.google.com/docs/firestore)
- [Storage Guides](https://firebase.google.com/docs/storage)
