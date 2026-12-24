// المحتوى الافتراضي للموقع. لوحة التحكم تحفظ التعديلات في site.json وتحلّ محل هذه القيم.
window.AMAL_DEFAULTS = {
  brand: "مفروشات الأمل",
  theme: "auto", // auto | light | dark
  place: { city: "إعزاز", alt: "اعزاز", region: "حلب" }, // المدينة: تظهر في عنوان الموقع ونتائج Google
  sections: { strip: true, parade: true, products: true, prices: true, steps: true, reviews: true, reno: true, order: true, contact: true },
  hero: {
    title: "أطقم كنب وزوايا وطراريح، تُفصَّل على ذوقك",
    text: "صناعة محلية بخشب متين وإسفنج عالي الكثافة. اختر الموديل والقماش واللون والمقاس، ونحن نفصّله لك ونوصله إلى بيتك (التوصيل مأجور).",
    btn1: "تصفّح الموديلات",
    btn2: "راسلنا عبر واتساب",
    img: "p5.jpg"
  },
  strip: ["تفصيل حسب مقاس غرفتك", "تشكيلة واسعة من الأقمشة والألوان", "توصيل مأجور إلى منزلك", "خشب متين وإسفنج عالي الكثافة"],
  parade: ["كنب", "طقم زاوية", "طقم طراريح", "صوفايات", "تفصيل حسب الطلب", "توصيل مأجور"],
  products: {
    title: "موديلاتنا",
    text: "اضغط \"اطلب\" لتُفتح رسالة واتساب جاهزة باسم الموديل.",
    note: "جميع الصور من أعمالنا. يختلف السعر حسب القماش والمقاس، فاسألنا عبر واتساب.",
    orderBtn: "اطلب عبر واتساب",
    allLabel: "الكل"
  },
  // shape: sofa | classic | corner | floor (شكل الرسم في معاينة "فصّل طقمك")
  categories: [
    { id: "kanab", name: "كنب", shape: "classic" },
    { id: "sofa", name: "صوفايات", shape: "sofa" },
    { id: "corner", name: "طقم زاوية", shape: "corner" },
    { id: "tarr", name: "طقم طراريح", shape: "floor" }
  ],
  // فئات الأسعار: تظهر فقط إذا أضاف صاحب المحل فئة واحدة على الأقل
  prices: {
    title: "فئات الأسعار",
    text: "الأسعار تقريبية، وتختلف حسب القماش والمقاس والتفاصيل.",
    currency: "ل.س",
    items: [] // { name, from, to, desc }
  },
  // آراء الزبائن: تظهر فقط إذا أُضيف رأي واحد على الأقل
  reno: {
    title: "تجديد الأطقم القديمة",
    text: "نجدّد طقمك القديم ليرجع كالجديد. اسحب الخط على الصورة لترى الفرق.",
    button: "جدّد طقمك",
    items: []
  },
  reviews: {
    title: "آراء زبائننا",
    items: [] // { name, city, text, stars }
  },
  steps: {
    title: "كيف تطلب؟",
    items: [
      { title: "اختر الموديل", text: "من موديلاتنا، أو أرسل صورة أعجبتك من أي مكان." },
      { title: "حدد القماش والمقاس", text: "أرسل لنا قياس الجدار أو الغرفة واللون الذي تريده." },
      { title: "نتفق على السعر والموعد", text: "نرسل إليك عينات القماش والسعر النهائي ومدة التفصيل." },
      { title: "التوصيل إلى منزلك", text: "نوصل الطقم إلى منزلك مقابل أجرة توصيل." }
    ]
  },
  order: {
    title: "فصّل طقمك",
    text: "املأ التفاصيل لتُفتح رسالة واتساب جاهزة بكل ما اخترته.",
    button: "أرسل الطلب عبر واتساب",
    intro: "مرحبًا، أودّ تفصيل طقم:",
    // type: category | colors | select | text | number | textarea
    fields: [
      { label: "نوع الطقم", type: "category" },
      { label: "نوع القماش", type: "select", options: ["مخمل", "شانيل", "كتان", "جوخ", "جلد", "لا أعرف، ساعدوني في الاختيار"] },
      { label: "اللون", type: "colors" },
      { label: "الطول التقريبي (سم)", type: "number", placeholder: "مثلًا 300" },
      { label: "المدينة", type: "text", placeholder: "دمشق، حلب، حمص…" },
      { label: "ملاحظات", type: "textarea", placeholder: "مثلًا: أريد الزاوية على اليمين مع طاولة وسط" }
    ],
    colors: [
      { name: "خمري", hex: "#6b1d33" }, { name: "بيج", hex: "#d9c3ae" }, { name: "رمادي", hex: "#8d8a8c" },
      { name: "كحلي", hex: "#24304f" }, { name: "زيتي", hex: "#5d6435" }, { name: "عسلي", hex: "#c88a3a" },
      { name: "سكري", hex: "#efe6d6" }, { name: "بني", hex: "#5b3a29" }
    ]
  },
  contact: {
    title: "تواصل معنا",
    phone: "963959219308",
    address: "سوريا، مدينة اعزاز",
    hours: "يوميًا من 9 صباحًا حتى 9 مساءً، والجمعة عطلة",
    waMsg: "مرحبًا، أودّ الاستفسار عن مفروشاتكم",
    // type: whatsapp | telegram | facebook | instagram | tiktok | youtube | link
    links: [],
    map: null, // { lat, lng }
    mapTitle: "موقع المعرض على الخريطة"
  },
  app: { show: true, text: "حمّل تطبيق الأندرويد", url: "https://github.com/TheProgrammerOmarAl-Shami/amal-furniture/releases/latest/download/amal.apk" },
  footer: "© مفروشات الأمل"
};
