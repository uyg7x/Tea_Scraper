/** Runs in the browser: sections fade in as you scroll to them. */
const sections = document.querySelectorAll(".reveal");
if ("IntersectionObserver" in window) {
    document.documentElement.classList.add("js");
    const watcher = new IntersectionObserver(entries => {
        for (const entry of entries) {
            if (!entry.isIntersecting)
                continue;
            entry.target.classList.add("seen");
            watcher.unobserve(entry.target);
        }
    }, { rootMargin: "0px 0px -40px 0px" });
    sections.forEach(section => watcher.observe(section));
}
export {};
