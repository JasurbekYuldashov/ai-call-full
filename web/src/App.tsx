import { QueryClientProvider } from "@tanstack/react-query";
import { useEffect } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Toaster } from "sonner";

import { PublicLayout } from "@/components/landing/PublicLayout";
import { AppShell } from "@/components/layout/AppShell";
import { RequireAuth } from "@/features/auth/RequireAuth";
import { queryClient } from "@/lib/queryClient";
import { AboutPage } from "@/pages/About";
import { AgentEditPage } from "@/pages/AgentEdit";
import { AgentsPage } from "@/pages/Agents";
import { ApiKeysPage } from "@/pages/ApiKeys";
import { BlogPage } from "@/pages/Blog";
import { BlogPostPage } from "@/pages/BlogPost";
import { CallsPage } from "@/pages/Calls";
import { CampaignsPage } from "@/pages/Campaigns";
import { ContactPage } from "@/pages/Contact";
import { ContactsPage } from "@/pages/Contacts";
import { DashboardPage } from "@/pages/Dashboard";
import { FeaturesPage } from "@/pages/Features";
import { FlowsPage } from "@/pages/Flows";
import { ForgotPage } from "@/pages/Forgot";
import { KnowledgeBasePage } from "@/pages/KnowledgeBase";
import { LandingPage } from "@/pages/Landing";
import { LivePage } from "@/pages/Live";
import { LoginPage } from "@/pages/Login";
import { OnboardingPage } from "@/pages/Onboarding";
import { PricingPage } from "@/pages/Pricing";
import { ResetPage } from "@/pages/Reset";
import { SettingsPage } from "@/pages/Settings";
import { SignupPage } from "@/pages/Signup";
import { SipTrunksPage } from "@/pages/SipTrunks";
import { TestimonialsPage } from "@/pages/Testimonials";
import { VerifyPage } from "@/pages/Verify";
import { WebhooksPage } from "@/pages/Webhooks";
import { AdminAuditPage } from "@/pages/admin/AdminAudit";
import { AdminErrorsPage } from "@/pages/admin/AdminErrors";
import { AdminLayout } from "@/pages/admin/AdminLayout";
import { AdminOrgsPage } from "@/pages/admin/AdminOrgs";
import { AdminSettingsPage } from "@/pages/admin/AdminSettings";
import { AdminStatsPage } from "@/pages/admin/AdminStats";
import { AdminUsersPage } from "@/pages/admin/AdminUsers";
import { applyTheme, useThemeStore } from "@/stores/theme";

export default function App() {
  const theme = useThemeStore((s) => s.theme);
  useEffect(() => applyTheme(theme), [theme]);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<PublicLayout />}>
            <Route path="/" element={<LandingPage />} />
            <Route path="/features" element={<FeaturesPage />} />
            <Route path="/pricing" element={<PricingPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/testimonials" element={<TestimonialsPage />} />
            <Route path="/contact" element={<ContactPage />} />
            <Route path="/blog" element={<BlogPage />} />
            <Route path="/blog/:slug" element={<BlogPostPage />} />
          </Route>

          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route path="/verify" element={<VerifyPage />} />
          <Route path="/forgot" element={<ForgotPage />} />
          <Route path="/reset" element={<ResetPage />} />

          <Route element={<RequireAuth />}>
            <Route path="/onboarding" element={<OnboardingPage />} />
            <Route path="/app" element={<AppShell />}>
              <Route index element={<DashboardPage />} />
              <Route path="agents" element={<AgentsPage />} />
              <Route path="agents/:id" element={<AgentEditPage />} />
              <Route path="flows" element={<FlowsPage />} />
              <Route path="knowledge" element={<KnowledgeBasePage />} />
              <Route path="contacts" element={<ContactsPage />} />
              <Route path="campaigns" element={<CampaignsPage />} />
              <Route path="calls" element={<CallsPage />} />
              <Route path="live" element={<LivePage />} />
              <Route path="webhooks" element={<WebhooksPage />} />
              <Route path="api-keys" element={<ApiKeysPage />} />
              <Route path="sip-trunks" element={<SipTrunksPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>
          </Route>

          <Route element={<RequireAuth requireSuperAdmin />}>
            <Route path="/admin" element={<AdminLayout />}>
              <Route index element={<AdminStatsPage />} />
              <Route path="users" element={<AdminUsersPage />} />
              <Route path="orgs" element={<AdminOrgsPage />} />
              <Route path="errors" element={<AdminErrorsPage />} />
              <Route path="audit" element={<AdminAuditPage />} />
              <Route path="settings" element={<AdminSettingsPage />} />
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        <Toaster richColors closeButton position="top-right" />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
