import * as Haptics from 'expo-haptics';

// Read when the user taps, not when a screen renders. Subscribing to the
// preferences here made every screen redraw whenever any preference changed.
// PreferencesContext keeps this in sync, like the cache in lib/format.ts.
let hapticsEnabled = true;

export function setHapticsEnabled(enabled: boolean): void {
  hapticsEnabled = enabled;
}

const haptics = {
  impact: (style: Haptics.ImpactFeedbackStyle = Haptics.ImpactFeedbackStyle.Medium) => {
    if (hapticsEnabled) Haptics.impactAsync(style);
  },
  notification: (type: Haptics.NotificationFeedbackType) => {
    if (hapticsEnabled) Haptics.notificationAsync(type);
  },
};

/**
 * Wraps expo-haptics so every call site respects the user's Haptic
 * Feedback preference instead of firing unconditionally.
 */
export function useHaptics() {
  return haptics;
}
