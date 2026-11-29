# SevaVani Mobile App

React Native (Expo) mobile app for ASHA/Anganwadi workers.

## Prerequisites

- Node.js 20+
- pnpm 9+
- Expo CLI (`npm install -g @expo/cli`)
- Android Studio (for Android development)
- EAS CLI (`npm install -g eas-cli`)

## Setup

```bash
cd apps/mobile
pnpm install
cp .env.example .env
```

## Development

```bash
# Start Expo dev server
pnpm start

# Run on Android (requires Expo Development Build)
pnpm android

# Run on iOS (requires Expo Development Build)
pnpm ios
```

## Building

```bash
# Prebuild for Android
pnpm prebuild

# Build development client
eas build --profile development --platform android

# Build preview APK
eas build --profile preview --platform android

# Build production AAB
eas build --profile production --platform android
```

## Project Structure

```
src/
├── app/                    # Expo Router screens
│   ├── (tabs)/            # Tab-based navigation
│   ├── record.tsx         # Voice recording screen
│   ├── review/            # Review extracted data
│   ├── households/        # Household management
│   ├── beneficiary/       # Beneficiary details
│   ├── tasks.tsx          # Due visits & vaccines
│   ├── alerts.tsx         # Alerts list
│   ├── ask.tsx            # Voice query
│   ├── summary.tsx        # Shift summary
│   └── settings.tsx       # Settings
├── components/            # Reusable UI components
├── features/              # Feature-specific code
│   └── auth/              # Authentication
├── hooks/                 # Custom React hooks
├── api/                   # API client & types
├── i18n/                  # Internationalization
├── theme/                 # Design tokens
└── utils/                 # Utility functions
```

## Key Technologies

- **Expo Router** - File-based routing
- **TanStack Query** - Server state management
- **Zustand** - Client state management
- **React Native Reanimated** - Animations
- **React Native Gesture Handler** - Gestures
- **Expo Audio** - Audio recording
- **Expo Haptics** - Haptic feedback
- **Expo Notifications** - Push notifications
- **i18next** - Internationalization
- **Victory Native** - Charts
- **Zod** - Schema validation

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `EXPO_PUBLIC_API_URL` | API base URL | `http://10.0.2.2:8000` |

## Testing

```bash
pnpm test          # Run tests
pnpm typecheck     # TypeScript type checking
pnpm lint          # ESLint
```

## Permissions (Android)

- `RECORD_AUDIO` - Voice recording
- `POST_NOTIFICATIONS` - Push notifications
- `VIBRATE` - Haptic feedback
- `INTERNET` - Network access