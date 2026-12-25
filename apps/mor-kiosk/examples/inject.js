// Runs once per page load, after the page's own markup is in place.
// This one hides the pointer and reloads the page every hour.
document.documentElement.style.cursor = 'none';
setTimeout(() => location.reload(), 60 * 60 * 1000);
