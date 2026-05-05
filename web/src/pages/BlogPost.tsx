import { ArrowLeft, Calendar } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useParams } from "react-router-dom";

import { SEO } from "@/components/landing/SEO";
import { blogPosts } from "@/data/blog";

function pickLang(l: string): "uz" | "ru" | "en" {
  if (l?.startsWith("ru")) return "ru";
  if (l?.startsWith("en")) return "en";
  return "uz";
}

function renderMarkdown(md: string) {
  const html = md
    .split("\n")
    .map((line) => {
      if (line.startsWith("## ")) return `<h2 class="text-2xl font-bold mt-8 mb-3">${line.slice(3)}</h2>`;
      if (line.startsWith("# "))  return `<h1 class="text-3xl font-bold mt-8 mb-4">${line.slice(2)}</h1>`;
      if (line.startsWith("- ✅ ")) return `<li class="text-emerald-600">${line.slice(4)}</li>`;
      if (line.startsWith("- ❌ ")) return `<li class="text-rose-600">${line.slice(4)}</li>`;
      if (line.startsWith("- "))  return `<li>${line.slice(2)}</li>`;
      if (line.trim() === "")     return "";
      return `<p class="leading-relaxed text-muted-foreground my-3">${line.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")}</p>`;
    })
    .join("\n");
  return html.replace(/(<li[^>]*>.*?<\/li>\s*)+/gs, "<ul class='list-disc pl-6 space-y-1 my-3'>$&</ul>");
}

export function BlogPostPage() {
  const { slug } = useParams<{ slug: string }>();
  const { t, i18n } = useTranslation();
  const lang = pickLang(i18n.language);
  const post = blogPosts.find((p) => p.slug === slug);

  if (!post) return <Navigate to="/blog" replace />;
  const content = post.i18n[lang];
  const related = blogPosts.filter((p) => p.slug !== post.slug).slice(0, 3);

  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "BlogPosting",
    "headline": content.title,
    "description": content.excerpt,
    "datePublished": post.publishedAt,
    "author": { "@type": "Person", "name": post.author },
  };

  return (
    <>
      <SEO
        title={content.title}
        description={content.excerpt}
        path={`/blog/${post.slug}`}
        type="article"
        publishedAt={post.publishedAt}
        author={post.author}
        jsonLd={jsonLd}
      />

      <article className="container mx-auto px-4 py-16 max-w-3xl">
        <Link to="/blog" className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-primary mb-6">
          <ArrowLeft className="h-4 w-4" />{t("blog.back")}
        </Link>
        <h1 className="text-4xl font-bold mb-4">{content.title}</h1>
        <div className="flex items-center gap-3 text-sm text-muted-foreground mb-8">
          <span className="flex items-center gap-1"><Calendar className="h-4 w-4" />{post.publishedAt}</span>
          <span>·</span><span>{post.author}</span>
          <span>·</span><span>{t("blog.min_read", { n: content.readMin })}</span>
        </div>
        <div dangerouslySetInnerHTML={{ __html: renderMarkdown(content.body) }} />
      </article>

      <section className="container mx-auto px-4 pb-20 max-w-3xl">
        <h3 className="text-xl font-semibold mb-4">{t("blog.related")}</h3>
        <div className="grid gap-3">
          {related.map((p) => (
            <Link key={p.slug} to={`/blog/${p.slug}`} className="block p-4 border rounded-lg hover:border-primary">
              <div className="font-medium">{p.i18n[lang].title}</div>
              <div className="text-xs text-muted-foreground mt-1">{p.publishedAt}</div>
            </Link>
          ))}
        </div>
      </section>
    </>
  );
}
