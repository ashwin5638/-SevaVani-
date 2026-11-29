import { Stack } from "expo-router";
import { Providers } from "@/providers";
import { useAuth } from "@/features/auth/useAuth";
import { useEffect } from "react";
import { AlertBanner } from "@/components/AlertBanner";

export default function RootLayout() {
  const { initializeAuth } = useAuth();

  useEffect(() => {
    initializeAuth();
  }, [initializeAuth]);

  return (
    <Providers>
      <Stack screenOptions={{ headerShown: false }}>
        <Stack.Screen name="index" />
        <Stack.Screen name="login" />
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
  );
}