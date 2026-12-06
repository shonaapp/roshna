// تطبيق روشنـا - JavaScript
console.log('روشنا - منصة البيع والشراء في بيشة');

// تحميل التفضيل المحفوظ
if (localStorage.getItem('theme') === 'dark') {
    document.body.classList.add('dark-mode');
}