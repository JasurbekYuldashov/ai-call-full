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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import api from "@/lib/api";

type SignupRes = {
  user_id: number;
  organization_id: number;
  email_sent: boolean;
  message: string;
};

export function SignupPage() {
  const { t, i18n } = useTranslation();
  const nav = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [orgName, setOrgName] = useState("");
  const [locale, setLocale] = useState(
    i18n.language?.startsWith("ru") ? "ru" : i18n.language?.startsWith("en") ? "en" : "uz",
  );

  const m = useMutation({
    mutationFn: async () => {
      const r = await api.post<SignupRes>("/auth/signup", {
        email, password, full_name: fullName, organization_name: orgName, locale,
      });
      return r.data;
    },
    onSuccess: () => {
      toast.success(t("auth.signup_ok"));
      nav(`/verify?email=${encodeURIComponent(email)}`, { replace: true });
    },
    onError: (err: any) => {
      const code = err?.response?.status;
      if (code === 409) toast.error(t("auth.email_taken"));
      else toast.error(err?.response?.data?.detail ?? "Error");
    },
  });

  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/30 p-4">
      <div className="w-full max-w-md space-y-4">
        <div className="flex justify-end"><LanguageSwitcher /></div>
        <Card>
          <CardHeader>
            <CardTitle className="text-2xl">{t("auth.signup_title")}</CardTitle>
            <CardDescription>{t("auth.signup_sub")}</CardDescription>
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
                <Label htmlFor="full_name">{t("auth.full_name")}</Label>
                <Input id="full_name" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
              </div>
              <div className="space-y-2">
                <Label htmlFor="org">{t("auth.org_name")}</Label>
                <Input id="org" value={orgName} onChange={(e) => setOrgName(e.target.value)} required />
              </div>
              <div className="space-y-2">
                <Label htmlFor="email">{t("auth.email")}</Label>
                <Input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
              </div>
              <div className="space-y-2">
                <Label htmlFor="password">{t("auth.password")}</Label>
                <Input id="password" type="password" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} required />
              </div>
              <div className="space-y-2">
                <Label>{t("auth.language")}</Label>
                <Select value={locale} onValueChange={setLocale}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="uz">O'zbek</SelectItem>
                    <SelectItem value="ru">Русский</SelectItem>
                    <SelectItem value="en">English</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <Button type="submit" className="w-full" disabled={m.isPending}>
                {m.isPending ? t("auth.login_loading") : t("auth.signup_btn")}
              </Button>
              <p className="text-center text-sm text-muted-foreground">
                {t("auth.have_account")}{" "}
                <Link to="/login" className="text-primary hover:underline">
                  {t("nav.login")}
                </Link>
              </p>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
