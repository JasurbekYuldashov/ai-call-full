import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import api from "@/lib/api";

export function ForgotPage() {
  const { t } = useTranslation();
  const [email, setEmail] = useState("");

  const m = useMutation({
    mutationFn: async () => api.post("/auth/forgot", { email }),
    onSuccess: () => toast.success(t("auth.forgot_done")),
  });

  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/30 p-4">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>{t("auth.forgot_title")}</CardTitle>
          <CardDescription>{t("auth.forgot_done")}</CardDescription>
        </CardHeader>
        <CardContent>
          <form
            className="space-y-4"
            onSubmit={(e) => {
              e.preventDefault();
              m.mutate();
            }}
          >
            <div className="space-y-2">
              <Label htmlFor="email">{t("auth.email")}</Label>
              <Input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </div>
            <Button type="submit" className="w-full" disabled={m.isPending}>
              {t("auth.forgot_btn")}
            </Button>
            <Link to="/login" className="block text-center text-sm text-muted-foreground hover:text-primary">
              {t("nav.login")}
            </Link>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
