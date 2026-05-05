import { Calendar } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { SEO } from "@/components/landing/SEO";
import { Card, CardContent } from "@/components/ui/card";
import { blogPosts } from "@/data/blog";

function pickLang(l: string): "uz" | "ru" | "en" {
  if (l?.startsWith("ru")) return "ru";
  if (l?.startsWith("en")) return "en";
  return "uz";
}

export function BlogPage() {
  const { t, i18n } = useTranslation();
  const lang = pickLang(i18n.language);
  const sorted = [...blogPosts].sort((a, b) => b.publishedAt.localeCompare(a.publishedAt));

  return (
    <>
      <SEO title={t("blog.title")} description={t("blog.sub")} path="/blog" />

      <section className="container mx-auto px-4 py-20 text-center">
        <h1 className="text-4xl md:text-5xl font-bold">{t("blog.title")}</h1>
        <p className="mt-4 text-lg text-muted-foreground">{t("blog.sub")}</p>
      </section>

      <section className="container mx-auto px-4 pb-20 max-w-4xl">
        <div className="grid gap-6">
          {sorted.map((post) => (
            <Link key={post.slug} to={`/blog/${post.slug}`}>
              <Card className="hover:border-primary transition-colors">
                <CardContent className="p-6 space-y-3">
                  <div className="flex items-center gap-3 text-xs text-muted-foreground">
                    <span className="flex items-center gap-1"><Calendar className="h-3 w-3" />{post.publishedAt}</span>
                    <span>·</span>
                    <span>{post.author}</span>
                    <span>·</span>
                    <span>{t("blog.min_read", { n: post.i18n[lang].readMin })}</span>
                  </div>
                  <h2 className="text-xl font-semibold">{post.i18n[lang].title}</h2>
                  <p className="text-muted-foreground">{post.i18n[lang].excerpt}</p>
                  <div className="flex gap-2">
                    {post.tags.map((tg) => (
                      <span key={tg} className="text-xs px-2 py-0.5 rounded-full bg-muted">{tg}</span>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      </section>
    </>
  );
}
