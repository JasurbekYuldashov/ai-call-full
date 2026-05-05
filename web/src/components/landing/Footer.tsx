import { PhoneCall } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

export function Footer() {
  const { t } = useTranslation();
  const sections = [
    {
      title: t("footer.product"),
      links: [
        { to: "/features", label: t("nav.features") },
        { to: "/pricing", label: t("nav.pricing") },
        { to: "/testimonials", label: t("nav.testimonials") },
      ],
    },
    {
      title: t("footer.company"),
      links: [
        { to: "/about", label: t("nav.about") },
        { to: "/blog", label: t("nav.blog") },
        { to: "/contact", label: t("nav.contact") },
      ],
    },
    {
      title: t("footer.legal"),
      links: [
        { to: "/terms", label: t("footer.terms") },
        { to: "/privacy", label: t("footer.privacy") },
      ],
    },
  ];

  return (
    <footer className="border-t bg-muted/20">
      <div className="container mx-auto px-4 py-12 grid gap-8 md:grid-cols-4">
        <div>
          <Link to="/" className="flex items-center gap-2 font-bold text-lg">
            <PhoneCall className="h-5 w-5 text-primary" />
            {t("brand")}
          </Link>
          <p className="mt-3 text-sm text-muted-foreground max-w-xs">{t("tagline")}</p>
        </div>
        {sections.map((s) => (
          <div key={s.title}>
            <h4 className="font-semibold text-sm mb-3">{s.title}</h4>
            <ul className="space-y-2 text-sm">
              {s.links.map((l) => (
                <li key={l.to}>
                  <Link to={l.to} className="text-muted-foreground hover:text-primary">{l.label}</Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t">
        <div className="container mx-auto px-4 py-6 text-center text-xs text-muted-foreground">
          © {new Date().getFullYear()} {t("brand")}. {t("footer.rights")}
        </div>
      </div>
    </footer>
  );
}
