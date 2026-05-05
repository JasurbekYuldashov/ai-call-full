import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { LanguageSwitcher } from "@/components/common/LanguageSwitcher";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import api from "@/lib/api";
import { useAuthStore } from "@/stores/auth";

type LoginRes = {
  access_token: string;
  refresh_token: string;
  expires_in: number;
};

export function LoginPage() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const setTokens = useAuthStore((s) => s.setTokens);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [needsVerify, setNeedsVerify] = useState(false);

  const m = useMutation({
    mutationFn: async () => {
      const r = await api.post<LoginRes>("/auth/login", { email, password });
      return r.data;
    },
    onSuccess: (data) => {
      setTokens(data.access_token, data.refresh_token);
      nav("/app", { replace: true });
    },
    onError: (err: any) => {
      const code = err?.response?.status;
      const detail = err?.response?.data?.detail ?? "";
      if (code === 403 && detail.toLowerCase().includes("email")) {
        setNeedsVerify(true);
        toast.error(t("auth.email_not_verified"));
      } else {
        setNeedsVerify(false);
        toast.error(t("auth.bad_creds"));
      }
    },
  });

  const resend = useMutation({
    mutationFn: async () => api.post("/auth/resend-verify", { email }),
    onSuccess: () => {
      toast.success(t("auth.verify_check_inbox"));
      nav(`/verify?email=${encodeURIComponent(email)}`);
    },
    onError: () => toast.error(t("contact.fail")),
  });

  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/30 p-4">
      <div className="w-full max-w-sm space-y-4">
        <div className="flex justify-end"><LanguageSwitcher /></div>
        <Card>
          <CardHeader>
            <CardTitle className="text-2xl">{t("auth.login_title")}</CardTitle>
            <CardDescription>{t("brand")}</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); m.mutate(); }}>
              <div className="space-y-2">
                <Label htmlFor="email">{t("auth.email")}</Label>
                <Input id="email" type="email" value={email} onChange={(e) => { setEmail(e.target.value); setNeedsVerify(false); }} required />
              </div>
              <div className="space-y-2">
                <Label htmlFor="password">{t("auth.password")}</Label>
                <Input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
              </div>
              <Button type="submit" className="w-full" disabled={m.isPending}>
                {m.isPending ? t("auth.login_loading") : t("auth.login_btn")}
              </Button>

              {needsVerify && (
                <div className="rounded-md border border-amber-300 bg-amber-50 p-3 space-y-2">
                  <p className="text-sm text-amber-900">{t("auth.email_not_verified")}</p>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    className="w-full"
                    disabled={resend.isPending || !email}
                    onClick={() => resend.mutate()}
                  >
                    {resend.isPending ? t("common.loading") : t("auth.resend")}
                  </Button>
                </div>
              )}

              <div className="flex justify-between text-sm">
                <Link to="/forgot" className="text-muted-foreground hover:text-primary">
                  {t("auth.forgot_link")}
                </Link>
                <Link to="/signup" className="text-primary hover:underline">
                  {t("auth.no_account")} {t("nav.signup")}
                </Link>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
