import { Check, Minus } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { SEO } from "@/components/landing/SEO";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type Tier = "starter" | "pro" | "ent";

function PriceCard({ tier, billing, popular }: { tier: Tier; billing: "month" | "year"; popular?: boolean }) {
  const { t } = useTranslation();
  const features: Record<Tier, string[]> = {
    starter: [
      t("pricing.feat_minutes",  { n: "500" }),
      t("pricing.feat_agents",   { n: "2" }),
      t("pricing.feat_users",    { n: "3" }),
      t("pricing.feat_kb",       { n: "100" }),
      t("pricing.feat_audit"),
      t("pricing.feat_support",  { type: "Email" }),
    ],
    pro: [
      t("pricing.feat_minutes",  { n: "5,000" }),
      t("pricing.feat_agents",   { n: "10" }),
      t("pricing.feat_users",    { n: "20" }),
      t("pricing.feat_kb",       { n: "1000" }),
      t("pricing.feat_audit"),
      t("pricing.feat_support",  { type: "Priority" }),
      t("pricing.feat_sla",      { pct: "99.9%" }),
    ],
    ent: [
      t("pricing.feat_unlimited_minutes"),
      t("pricing.feat_unlimited_agents"),
      t("pricing.feat_users",    { n: "∞" }),
      t("pricing.feat_kb",       { n: "∞" }),
      t("pricing.feat_audit"),
      t("pricing.feat_dedicated"),
      t("pricing.feat_white_label"),
      t("pricing.feat_sla",      { pct: "99.99%" }),
    ],
  };
  const yearlyDiscount = 0.8;
  const rawPrice = t(`pricing.${tier}_price`);
  const numeric = parseFloat(rawPrice.replace(/[^\d.]/g, ""));
  const isContact = tier === "ent";
  const display = isContact
    ? rawPrice
    : billing === "year"
      ? new Intl.NumberFormat().format(Math.round(numeric * yearlyDiscount))
      : new Intl.NumberFormat().format(numeric);

  return (
    <Card className={popular ? "border-primary shadow-lg relative" : ""}>
      {popular && (
        <Badge className="absolute -top-3 left-1/2 -translate-x-1/2">{t("pricing.popular")}</Badge>
      )}
      <CardHeader>
        <CardTitle>{t(`pricing.${tier}`)}</CardTitle>
        <p className="text-sm text-muted-foreground">{t(`pricing.${tier}_d`)}</p>
      </CardHeader>
      <CardContent className="space-y-6">
        <div>
          <div className="flex items-baseline gap-1">
            <span className="text-4xl font-bold">{display}</span>
            {!isContact && <span className="text-muted-foreground text-sm">{t("pricing.month")}</span>}
          </div>
          {!isContact && billing === "year" && (
            <p className="text-xs text-primary mt-1">{t("pricing.save")}</p>
          )}
        </div>
        <Link to={isContact ? "/contact" : "/signup"} className="block">
          <Button className="w-full" variant={popular ? "default" : "outline"}>
            {isContact ? t("nav.contact") : t("pricing.cta")}
          </Button>
        </Link>
        <ul className="space-y-2 text-sm">
          {features[tier].map((f) => (
            <li key={f} className="flex gap-2">
              <Check className="h-4 w-4 text-primary shrink-0 mt-0.5" />
              <span>{f}</span>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}

const compareRows = [
  { key: "minutes", starter: "500", pro: "5,000", ent: "∞" },
  { key: "agents",  starter: "2", pro: "10", ent: "∞" },
  { key: "users",   starter: "3", pro: "20", ent: "∞" },
  { key: "kb",      starter: "100 MB", pro: "1 GB", ent: "∞" },
  { key: "audit",   starter: true, pro: true, ent: true },
  { key: "webhook", starter: true, pro: true, ent: true },
  { key: "sla",     starter: "—", pro: "99.9%", ent: "99.99%" },
  { key: "white",   starter: false, pro: false, ent: true },
  { key: "manager", starter: false, pro: false, ent: true },
];

const compareLabels: Record<string, string> = {
  minutes: "Minutes / month",
  agents:  "AI agents",
  users:   "Users",
  kb:      "Knowledge base",
  audit:   "Audit log",
  webhook: "Webhooks + API",
  sla:     "SLA",
  white:   "White-label",
  manager: "Dedicated manager",
};

function CompareCell({ value }: { value: string | boolean }) {
  if (value === true)  return <Check className="h-4 w-4 text-primary mx-auto" />;
  if (value === false) return <Minus className="h-4 w-4 text-muted-foreground mx-auto" />;
  return <span className="text-sm">{value}</span>;
}

export function PricingPage() {
  const { t } = useTranslation();
  const [billing, setBilling] = useState<"month" | "year">("month");

  return (
    <>
      <SEO title={t("pricing.title")} description={t("pricing.sub")} path="/pricing" />

      <section className="container mx-auto px-4 py-20 text-center">
        <h1 className="text-4xl md:text-5xl font-bold">{t("pricing.title")}</h1>
        <p className="mt-4 text-lg text-muted-foreground">{t("pricing.sub")}</p>
        <div className="inline-flex mt-8 rounded-lg border p-1 bg-muted/30">
          <button
            onClick={() => setBilling("month")}
            className={`px-4 py-1.5 text-sm rounded ${billing === "month" ? "bg-background shadow-sm" : "text-muted-foreground"}`}
          >{t("pricing.monthly")}</button>
          <button
            onClick={() => setBilling("year")}
            className={`px-4 py-1.5 text-sm rounded flex items-center gap-2 ${billing === "year" ? "bg-background shadow-sm" : "text-muted-foreground"}`}
          >{t("pricing.yearly")} <Badge variant="secondary" className="text-[10px]">−20%</Badge></button>
        </div>
      </section>

      <section className="container mx-auto px-4 pb-20">
        <div className="grid gap-6 md:grid-cols-3 max-w-5xl mx-auto">
          <PriceCard tier="starter" billing={billing} />
          <PriceCard tier="pro"     billing={billing} popular />
          <PriceCard tier="ent"     billing={billing} />
        </div>
      </section>

      <section className="container mx-auto px-4 pb-20 max-w-5xl">
        <h2 className="text-2xl font-bold text-center mb-8">{t("pricing.compare_title")}</h2>
        <div className="border rounded-lg overflow-hidden">
          <table className="w-full">
            <thead className="bg-muted/30">
              <tr>
                <th className="text-left text-sm font-medium px-4 py-3">{t("pricing.compare_feature")}</th>
                <th className="text-center text-sm font-medium px-4 py-3">{t("pricing.compare_starter")}</th>
                <th className="text-center text-sm font-medium px-4 py-3 bg-primary/5">{t("pricing.compare_pro")}</th>
                <th className="text-center text-sm font-medium px-4 py-3">{t("pricing.compare_ent")}</th>
              </tr>
            </thead>
            <tbody>
              {compareRows.map((r) => (
                <tr key={r.key} className="border-t">
                  <td className="text-sm px-4 py-3">{compareLabels[r.key]}</td>
                  <td className="text-center px-4 py-3"><CompareCell value={r.starter} /></td>
                  <td className="text-center px-4 py-3 bg-primary/5"><CompareCell value={r.pro} /></td>
                  <td className="text-center px-4 py-3"><CompareCell value={r.ent} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="container mx-auto px-4 pb-20 max-w-3xl">
        <h2 className="text-2xl font-bold text-center mb-8">{t("pricing.faq_title")}</h2>
        <div className="space-y-4">
          {[1, 2, 3, 4].map((i) => (
            <Card key={i}>
              <CardContent className="p-6">
                <h3 className="font-semibold mb-2">{t(`pricing.faq_${i}_q`)}</h3>
                <p className="text-sm text-muted-foreground">{t(`pricing.faq_${i}_a`)}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>
    </>
  );
}
