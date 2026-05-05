import {
  BookOpen, MessageSquare, PhoneCall, ShieldCheck, Webhook, Workflow,
} from "lucide-react";
import { useTranslation } from "react-i18next";

import { SEO } from "@/components/landing/SEO";
import { Card, CardContent } from "@/components/ui/card";

export function FeaturesPage() {
  const { t } = useTranslation();
  const items = [
    { icon: MessageSquare, k: "1" },
    { icon: PhoneCall,     k: "2" },
    { icon: Workflow,      k: "3" },
    { icon: ShieldCheck,   k: "4" },
    { icon: BookOpen,      k: "5" },
    { icon: Webhook,       k: "6" },
  ];
  return (
    <>
      <SEO title={t("nav.features")} description={t("landing.hero_sub")} path="/features" />
      <section className="container mx-auto px-4 py-20 text-center">
        <h1 className="text-4xl md:text-5xl font-bold">{t("nav.features")}</h1>
        <p className="mt-4 text-lg text-muted-foreground max-w-2xl mx-auto">{t("landing.hero_sub")}</p>
      </section>
      <section className="container mx-auto px-4 pb-20">
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3 max-w-6xl mx-auto">
          {items.map(({ icon: Icon, k }) => (
            <Card key={k}>
              <CardContent className="p-6 space-y-3">
                <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center">
                  <Icon className="h-5 w-5 text-primary" />
                </div>
                <h3 className="font-semibold">{t(`landing.feature_${k}_t`)}</h3>
                <p className="text-sm text-muted-foreground">{t(`landing.feature_${k}_d`)}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>
    </>
  );
}
