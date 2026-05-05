import { useMutation } from "@tanstack/react-query";
import { Mail, Phone } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";

import { SEO } from "@/components/landing/SEO";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import api from "@/lib/api";

export function ContactPage() {
  const { t } = useTranslation();
  const [form, setForm] = useState({
    name: "", email: "", phone: "", company: "", size: "1_10", message: "",
  });

  const m = useMutation({
    mutationFn: async () => api.post("/leads", form),
    onSuccess: () => {
      toast.success(t("contact.ok"));
      setForm({ name: "", email: "", phone: "", company: "", size: "1_10", message: "" });
    },
    onError: () => toast.error(t("contact.fail")),
  });

  return (
    <>
      <SEO title={t("contact.title")} description={t("contact.sub")} path="/contact" />

      <section className="container mx-auto px-4 py-20 max-w-5xl grid gap-12 md:grid-cols-2">
        <div>
          <h1 className="text-3xl md:text-4xl font-bold">{t("contact.title")}</h1>
          <p className="mt-4 text-muted-foreground leading-relaxed">{t("contact.sub")}</p>
          <div className="mt-8 space-y-4">
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center">
                <Mail className="h-5 w-5 text-primary" />
              </div>
              <div>
                <div className="text-xs text-muted-foreground">{t("contact.or_email")}</div>
                <a href="mailto:sales@aicall.uz" className="font-medium hover:text-primary">sales@aicall.uz</a>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center">
                <Phone className="h-5 w-5 text-primary" />
              </div>
              <div>
                <div className="text-xs text-muted-foreground">{t("contact.or_phone")}</div>
                <a href="tel:+998901234567" className="font-medium hover:text-primary">+998 90 123 45 67</a>
              </div>
            </div>
          </div>
        </div>

        <Card>
          <CardHeader><CardTitle>Lead form</CardTitle></CardHeader>
          <CardContent>
            <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); m.mutate(); }}>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-2">
                  <Label>{t("contact.name")}</Label>
                  <Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
                </div>
                <div className="space-y-2">
                  <Label>{t("contact.company")}</Label>
                  <Input required value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-2">
                  <Label>{t("contact.email")}</Label>
                  <Input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
                </div>
                <div className="space-y-2">
                  <Label>{t("contact.phone")}</Label>
                  <Input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
                </div>
              </div>
              <div className="space-y-2">
                <Label>{t("contact.size")}</Label>
                <Select value={form.size} onValueChange={(v) => setForm({ ...form, size: v })}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="1_10">{t("contact.size_1_10")}</SelectItem>
                    <SelectItem value="11_50">{t("contact.size_11_50")}</SelectItem>
                    <SelectItem value="51_200">{t("contact.size_51_200")}</SelectItem>
                    <SelectItem value="201_plus">{t("contact.size_201_plus")}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>{t("contact.message")}</Label>
                <Textarea rows={4} placeholder={t("contact.message_ph")} value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} />
              </div>
              <Button type="submit" className="w-full" disabled={m.isPending}>
                {t("contact.submit")}
              </Button>
            </form>
          </CardContent>
        </Card>
      </section>
    </>
  );
}
