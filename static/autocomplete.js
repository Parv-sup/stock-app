document.addEventListener("DOMContentLoaded", function () {
    let input = document.querySelector(".input")
    input.addEventListener("keyup", function(e) {
        let html = ''
        if (input.value) {
            for (const row of companies) {
                if (row["name"].startsWith(input.value)) {
                    html += `<li>${row["name"]}</li>`
                }
            }
        }
        list = document.querySelector(".list").innerHTML = html
    });
});


