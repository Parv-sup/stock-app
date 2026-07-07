document.addEventListener("DOMContentLoaded", function () {
    let input = document.querySelector(".input")
    input.addEventListener("keyup", function(e) {
        let html = ''
        if (input.value) {
            let val = input.value.toLowerCase();
            for (const name in companies) {
                if (name.toLowerCase().startsWith(val)) {
                    html += `<li>${name} - ${companies[name]}</li>`
                }
            }
        }
        document.querySelector(".list").innerHTML = html;
        let items = document.querySelectorAll(".list li");
        for (let item of items) {
            item.addEventListener("click", function() {
                input.value = this.innerText.split(" - ")[1];
                document.querySelector(".list").innerHTML = '';
            });
        }
    });
});


