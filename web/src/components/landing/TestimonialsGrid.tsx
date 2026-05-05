import { Star } from "lucide-react";
import { useTranslation } from "react-i18next";

import { Card, CardContent } from "@/components/ui/card";
import { testimonials, type Testimonial } from "@/data/testimonials";

function pickLocale(i18nLang: string): "uz" | "ru" | "en" {
  if (i18nLang?.startsWith("ru")) return "ru";
  if (i18nLang?.startsWith("en")) return "en";
  return "uz";
}

function TItem({ tst, lang }: { tst: Testimonial; lang: "uz" | "ru" | "en" }) {
  return (
    <Card className="h-full">
      <CardContent className="p-6 space-y-4">
        <div className="flex gap-1">
          {Array.from({ length: tst.rating }).map((_, i) => (
            <Star key={i} className="h-4 w-4 fill-amber-400 text-amber-400" />
          ))}
        </div>
        <p className="text-sm leading-relaxed">"{tst.quote[lang]}"</p>
        <div className="flex items-center gap-3 pt-2">
          <div className="h-10 w-10 rounded-full bg-primary/10 flex items-center justify-center font-semibold text-primary">
            {tst.name.split(" ").map((s) => s[0]).join("").slice(0, 2)}
          </div>
          <div>
            <div className="font-medium text-sm">{tst.name}</div>
            <div className="text-xs text-muted-foreground">{tst.title[lang]}, {tst.company}</div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

export function TestimonialsGrid({ limit }: { limit?: number }) {
  const { i18n } = useTranslation();
  const lang = pickLocale(i18n.language);
  const items = limit ? testimonials.slice(0, limit) : testimonials;

  return (
    <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
      {items.map((tst) => <TItem key={tst.id} tst={tst} lang={lang} />)}
    </div>
  );
}
