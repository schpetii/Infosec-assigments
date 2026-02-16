$(function () {
    feather.replace(); // init feather icons

    const sourceView = document.querySelector("#source-view");
    const submitButton = document.querySelector("#submit-button");
    const urlInput = document.querySelector("#url-input");

    submitButton.addEventListener("click", function (event) {
        event.preventDefault();

        if (urlInput.value.length === 0)
            return;

        fetch("/source", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({"url": urlInput.value})
        }).then(x => x.text()).then(x => sourceView.innerHTML = Prism.highlight(x, Prism.languages.html, "html"));
    });
});
