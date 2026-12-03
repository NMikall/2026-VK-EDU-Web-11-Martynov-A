function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            // Does this cookie string begin with the name we want?
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

const csrftoken = getCookie('csrftoken');

const likeButtons = document.querySelectorAll('button[data-id]')

for (const item of likeButtons) {
    item.addEventListener('click', (e) => {
        const {id, kind, type} = item.dataset
        const counter = document.querySelector(`span[data-like-counter="${kind}-${id}"]`)

        const request = new Request(
            `/like/${kind}/${id}/${type}/`,
            {
                method: 'POST',
                headers: {'X-CSRFToken': csrftoken},
                mode: 'same-origin' // Do not send CSRF token to another domain.
            }
        );
        fetch(request).then(function (response) {
            if (response.status === 401) {
                alert("Please log in to vote.")
                window.location.assign('/login/')
            } else if (!response.ok) {
                response.json()
                    .then(data => alert(data?.error || "Could not save your vote."))
                    .catch(() => alert("Could not save your vote."))
            } else {
                response.json().then((data) => {
                        counter.innerText = data.count
                        const likeButton = counter.parentElement.querySelector('[data-type="like"]')
                        const dislikeButton = counter.parentElement.querySelector('[data-type="dislike"]')
                        const liked = data.my_vote === true
                        const disliked = data.my_vote === false
                        likeButton.classList.toggle('active', liked)
                        dislikeButton.classList.toggle('active', disliked)
                        likeButton.setAttribute('aria-pressed', String(liked))
                        dislikeButton.setAttribute('aria-pressed', String(disliked))
                    }
                ).catch((error) => alert("Could not read the server response."))
            }
        }).catch((error) => alert("Connection lost. Please try again."))
    })
}


const bestCheckboxes = document.querySelectorAll('input[data-answer-id]')

for (const item of bestCheckboxes) {
    item.addEventListener('change', () => {
        const {questionId, answerId} = item.dataset

        const request = new Request(`/best/${questionId}/${answerId}/`, {
            method: 'POST',
            headers: {'X-CSRFToken': csrftoken},
            mode: 'same-origin'
        })
        fetch(request).then((response) => {
            if (response.status === 401) {
                item.checked = !item.checked
                alert("Please log in to select the best answer.")
                window.location.assign("/login/")
                return
            } else if (!response.ok) {
                item.checked = !item.checked
                response.json()
                    .then(data => alert(data?.error || "Could not save your best answer selection."))
                    .catch(() => alert("Could not save your best answer selection."))
                return
            }
            for (const other of bestCheckboxes) {
                if (other !== item) other.checked = false
            }
        }).catch((error) => {
            item.checked = !item.checked
            alert("Connection lost. Please try again.")
            console.error(error)
        })
    })
}