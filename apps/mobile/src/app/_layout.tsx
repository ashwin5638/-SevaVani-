import { Stack } from "expo-router";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { Providers } from "@/providers";
import { useAuth, useAuthStore } from "@/hooks/useAuth";
import { useEffect } from "react";
import { AlertBanner } from "@/components/AlertBanner";

export default function RootLayout() {
  const { initializeAuth } = useAuth();

  useEffect(() => {
    const unsubscribe = useAuthStore.persist.onFinishHydration(() => {
      initializeAuth();
    });
    if (useAuthStore.persist.hasHydrated()) initializeAuth();
    return unsubscribe;
  }, [initializeAuth]);

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <Providers>
        <Stack screenOptions={{ headerShown: false }}>
          <Stack.Screen name="index" />
          <Stack.Screen name="login" />
          <Stack.Screen name="signup" />
          <Stack.Screen name="record" />
          <Stack.Screen name="review/[noteId]" />
          <Stack.Screen name="households/index" />
          <Stack.Screen name="households/[id]" />
          <Stack.Screen name="beneficiary/[id]" />
          <Stack.Screen name="tasks" />
          <Stack.Screen name="alerts" />
          <Stack.Screen name="ask" />
          <Stack.Screen name="summary" />
          <Stack.Screen name="settings" />
        </Stack>
        <AlertBanner />
      </Providers>
    </GestureHandlerRootView>
  );
}
