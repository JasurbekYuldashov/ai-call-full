import {
  ArrowRight, BookOpen, Headphones, Heart, MessageSquare,
  PhoneCall, ShieldCheck, ShoppingBag, Users, Webhook, Workflow,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { ExampleCallDemo } from "@/components/landing/ExampleCallDemo";
import { SEO } from "@/components/landing/SEO";
import { TestimonialsGrid } from "@/components/landing/TestimonialsGrid";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

function Feature({ icon: Icon, title, desc }: { icon: any; title: string; desc: string }) {
  return (
    <Card>
      <CardContent className="p-6 space-y-3">
        <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center">
          <Icon className="h-5 w-5 text-primary" />
        </div>
        <h3 className="font-semibold">{title}</h3>
        <p className="text-sm text-muted-foreground">{desc}</p>
      </CardContent>
    </Card>
  );
}

function UseCase({ icon: Icon, title, desc }: { icon: any; title: string; desc: string }) {
  return (
    <div className="flex gap-4">
      <div className="h-10 w-10 shrink-0 rounded-lg bg-primary/10 flex items-center justify-center">
        <Icon className="h-5 w-5 text-primary" />
      </div>
      <div>
        <h4 className="font-semibold">{title}</h4>
        <p className="text-sm text-muted-foreground">{desc}</p>
      </div>
    </div>
  );
}

export function LandingPage() {
  const { t } = useTranslation();

  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "name": "AI Call",
    "applicationCategory": "BusinessApplication",
    "operatingSystem": "Web",
    "offers": { "@type": "Offer", "price": "0", "priceCurrency": "USD" },
    "aggregateRating": { "@type": "AggregateRating", "ratingValue": "4.9", "ratingCount": "127" },
  };

  return (
    <>
      <SEO
        title={t("landing.hero_title")}
        description={t("landing.hero_sub")}
        path="/"
        jsonLd={jsonLd}
      />

      <section className="container mx-auto px-4 py-24 text-center">
        <h1 className="text-4xl md:text-6xl font-bold tracking-tight max-w-4xl mx-auto">
          {t("landing.hero_title")}
        </h1>
        <p className="mt-6 text-lg text-muted-foreground max-w-2xl mx-auto">
          {t("landing.hero_sub")}
        </p>
        <div className="mt-10 flex flex-wrap justify-center gap-3">
          <Link to="/signup">
            <Button size="lg">{t("landing.cta_start")} <ArrowRight className="h-4 w-4 ml-2" /></Button>
          </Link>
          <a href="#demo">
            <Button size="lg" variant="outline">{t("landing.cta_demo")}</Button>
          </a>
        </div>

        <div className="mt-16 grid grid-cols-3 gap-6 max-w-2xl mx-auto">
          <div><div className="text-3xl font-bold">1.2M+</div><div className="text-xs text-muted-foreground mt-1">{t("landing.stats_calls")}</div></div>
          <div><div className="text-3xl font-bold">340+</div><div className="text-xs text-muted-foreground mt-1">{t("landing.stats_orgs")}</div></div>
          <div><div className="text-3xl font-bold">99.9%</div><div className="text-xs text-muted-foreground mt-1">{t("landing.stats_uptime")}</div></div>
        </div>
      </section>

      <section id="demo" className="container mx-auto px-4 py-12">
        <div className="max-w-3xl mx-auto"><ExampleCallDemo /></div>
      </section>

      <section id="features" className="container mx-auto px-4 py-20">
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          <Feature icon={MessageSquare} title={t("landing.feature_1_t")} desc={t("landing.feature_1_d")} />
          <Feature icon={PhoneCall}     title={t("landing.feature_2_t")} desc={t("landing.feature_2_d")} />
          <Feature icon={Workflow}      title={t("landing.feature_3_t")} desc={t("landing.feature_3_d")} />
          <Feature icon={ShieldCheck}   title={t("landing.feature_4_t")} desc={t("landing.feature_4_d")} />
          <Feature icon={BookOpen}      title={t("landing.feature_5_t")} desc={t("landing.feature_5_d")} />
          <Feature icon={Webhook}       title={t("landing.feature_6_t")} desc={t("landing.feature_6_d")} />
        </div>
      </section>

      <section className="bg-muted/20 py-20">
        <div className="container mx-auto px-4">
          <h2 className="text-3xl font-bold text-center mb-12">{t("landing.use_cases_title")}</h2>
          <div className="grid gap-8 md:grid-cols-2 max-w-4xl mx-auto">
            <UseCase icon={Users}       title={t("landing.uc_1_t")} desc={t("landing.uc_1_d")} />
            <UseCase icon={Headphones}  title={t("landing.uc_2_t")} desc={t("landing.uc_2_d")} />
            <UseCase icon={ShoppingBag} title={t("landing.uc_3_t")} desc={t("landing.uc_3_d")} />
            <UseCase icon={Heart}       title={t("landing.uc_4_t")} desc={t("landing.uc_4_d")} />
          </div>
        </div>
      </section>

      <section className="container mx-auto px-4 py-20">
        <h2 className="text-3xl font-bold text-center mb-2">{t("testimonials.title")}</h2>
        <p className="text-center text-muted-foreground mb-12">{t("testimonials.sub")}</p>
        <TestimonialsGrid limit={6} />
      </section>

      <section className="bg-primary text-primary-foreground py-20">
        <div className="container mx-auto px-4 text-center">
          <h2 className="text-3xl md:text-4xl font-bold mb-4">{t("landing.cta_bottom_title")}</h2>
          <p className="text-primary-foreground/90 mb-8 max-w-xl mx-auto">{t("landing.cta_bottom_sub")}</p>
          <div className="flex flex-wrap justify-center gap-3">
            <Link to="/signup"><Button size="lg" variant="secondary">{t("landing.cta_start")}</Button></Link>
            <Link to="/contact"><Button size="lg" variant="outline" className="bg-transparent text-primary-foreground border-primary-foreground/30 hover:bg-primary-foreground/10">{t("landing.cta_talk")}</Button></Link>
          </div>
        </div>
      </section>
    </>
  );
}
