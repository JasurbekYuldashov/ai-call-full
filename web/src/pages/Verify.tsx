import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import api from "@/lib/api";
import { useAuthStore } from "@/stores/auth";

export function VerifyPage() {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const nav = useNavigate();
  const setTokens = useAuthStore((s) => s.setTokens);

  const token = params.get("token");
  const email = params.get("email");

  const [state, setState] = useState<"idle" | "loading" | "ok" | "fail">(token ? "loading" : "idle");

  useEffect(() => {
    if (!token) return;
    api
      .post("/auth/verify", { token })
      .then((r) => {
        setTokens(r.data.access_token, r.data.refresh_token);
        setState("ok");
        toast.success(t("auth.verify_ok"));
        setTimeout(() => nav("/onboarding", { replace: true }), 800);
      })
      .catch(() => setState("fail"));
  }, [token, setTokens, nav, t]);

  const resend = async () => {
    if (!email) return;
    try {
      await api.post("/auth/resend-verify", { email });
      toast.success(t("auth.verify_check_inbox"));
    } catch {
      toast.error("Error");
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/30 p-4">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>{t("auth.verify_title")}</CardTitle>
          <CardDescription>
            {state === "loading" && t("auth.verify_loading")}
            {state === "ok" && t("auth.verify_ok")}
            {state === "fail" && t("auth.verify_failed")}
            {state === "idle" && t("auth.verify_check_inbox")}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {email && state !== "ok" && (
            <Button variant="outline" className="w-full" onClick={resend}>
              {t("auth.resend")}
            </Button>
          )}
          <Link to="/login">
            <Button variant="ghost" className="w-full">{t("nav.login")}</Button>
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}
