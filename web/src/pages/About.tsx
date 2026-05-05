import { Lightbulb, Lock, Sparkles } from "lucide-react";
import { useTranslation } from "react-i18next";

import { SEO } from "@/components/landing/SEO";
import { Card, CardContent } from "@/components/ui/card";

const team = [
  { name: "Jasurbek Y.", role: "Founder, Engineering" },
  { name: "Nigora S.",  role: "Customer Success" },
  { name: "Otabek K.",  role: "Voice & ML" },
  { name: "Aziza R.",   role: "Product" },
];

export function AboutPage() {
  const { t } = useTranslation();

  const valueIcons = [Lightbulb, Sparkles, Lock];

  return (
    <>
      <SEO title={t("about.title")} description={t("about.sub")} path="/about" />

      <section className="container mx-auto px-4 py-20 text-center">
        <h1 className="text-4xl md:text-5xl font-bold">{t("about.title")}</h1>
        <p className="mt-4 text-lg text-muted-foreground max-w-2xl mx-auto">{t("about.sub")}</p>
      </section>

      <section className="container mx-auto px-4 py-12 grid gap-12 md:grid-cols-2 max-w-5xl">
        <div>
          <h2 className="text-2xl font-bold mb-4">{t("about.mission_title")}</h2>
          <p className="text-muted-foreground leading-relaxed">{t("about.mission_text")}</p>
        </div>
        <div>
          <h2 className="text-2xl font-bold mb-4">{t("about.story_title")}</h2>
          <p className="text-muted-foreground leading-relaxed">{t("about.story_text")}</p>
        </div>
      </section>

      <section className="bg-muted/20 py-20">
        <div className="container mx-auto px-4">
          <h2 className="text-3xl font-bold text-center mb-12">{t("about.values_title")}</h2>
          <div className="grid gap-6 md:grid-cols-3 max-w-4xl mx-auto">
            {[1, 2, 3].map((i) => {
              const Icon = valueIcons[i - 1];
              return (
                <Card key={i}>
                  <CardContent className="p-6 space-y-3">
                    <Icon className="h-8 w-8 text-primary" />
                    <h3 className="font-semibold">{t(`about.value_${i}_t`)}</h3>
                    <p className="text-sm text-muted-foreground">{t(`about.value_${i}_d`)}</p>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      <section className="container mx-auto px-4 py-20">
        <h2 className="text-3xl font-bold text-center mb-12">{t("about.team_title")}</h2>
        <div className="grid gap-6 md:grid-cols-4 max-w-4xl mx-auto">
          {team.map((m) => (
            <div key={m.name} className="text-center">
              <div className="h-20 w-20 mx-auto rounded-full bg-primary/10 flex items-center justify-center font-bold text-2xl text-primary">
                {m.name.split(" ").map((s) => s[0]).join("")}
              </div>
              <div className="mt-3 font-medium">{m.name}</div>
              <div className="text-xs text-muted-foreground">{m.role}</div>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
