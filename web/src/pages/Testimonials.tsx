import { useTranslation } from "react-i18next";

import { SEO } from "@/components/landing/SEO";
import { TestimonialsGrid } from "@/components/landing/TestimonialsGrid";

export function TestimonialsPage() {
  const { t } = useTranslation();
  return (
    <>
      <SEO title={t("testimonials.title")} description={t("testimonials.sub")} path="/testimonials" />
      <section className="container mx-auto px-4 py-20 text-center">
        <h1 className="text-4xl md:text-5xl font-bold">{t("testimonials.title")}</h1>
        <p className="mt-4 text-lg text-muted-foreground">{t("testimonials.sub")}</p>
      </section>
      <section className="container mx-auto px-4 pb-20">
        <TestimonialsGrid />
      </section>
    </>
  );
}
