import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useSearchParams } from "react-router-dom";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import api from "@/lib/api";

export function ResetPage() {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const nav = useNavigate();
  const token = params.get("token") ?? "";
  const [password, setPassword] = useState("");

  const m = useMutation({
    mutationFn: async () => api.post("/auth/reset", { token, password }),
    onSuccess: () => {
      toast.success(t("common.save"));
      nav("/login", { replace: true });
    },
    onError: () => toast.error(t("auth.verify_failed")),
  });

  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/30 p-4">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>{t("auth.reset_title")}</CardTitle>
        </CardHeader>
        <CardContent>
          <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); m.mutate(); }}>
            <div className="space-y-2">
              <Label htmlFor="pwd">{t("auth.password")}</Label>
              <Input id="pwd" type="password" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} required />
            </div>
            <Button type="submit" className="w-full" disabled={m.isPending || !token}>
              {t("auth.reset_btn")}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
