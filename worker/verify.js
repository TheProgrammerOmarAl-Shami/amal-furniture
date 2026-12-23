// يردّ على ملف إثبات الملكية من Google بالاسم الحرفي (Cloudflare كان سيحوّل ‎.html‎ إلى عنوان بدونها).
// كل الطلبات الأخرى تذهب إلى ملفات الموقع كما هي.
const VERIFY = "/google9f10b08ab10c20ee.html";
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === VERIFY) {
      return new Response("google-site-verification: google9f10b08ab10c20ee.html", {
        headers: { "content-type": "text/html; charset=utf-8" }
      });
    }
    return env.ASSETS.fetch(request);
  }
};
