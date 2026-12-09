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

document.addEventListener('click', (e) => {
    const item = e.target.closest('button[data-id]')
    if (!item || item.disabled) return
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


document.addEventListener('change', (e) => {
    const item = e.target.closest('input[data-answer-id]')
    if (!item || item.disabled) return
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
        for (const other of document.querySelectorAll('input[data-answer-id]')) {
            if (other !== item) other.checked = false
        }
    }).catch((error) => {
        item.checked = !item.checked
        alert("Connection lost. Please try again.")
        console.error(error)
    })
})


const searchForm = document.getElementById('search-form')
const searchInput = document.getElementById('search-input')
const suggestions = document.getElementById('search-suggestions')
let searchTimer
let searchVersion = 0
searchInput.addEventListener('input', () => {
    clearTimeout(searchTimer)
    const version = ++searchVersion
    const query = searchInput.value.trim()
    suggestions.replaceChildren()
    suggestions.hidden = true
    if (!query) return
    searchTimer = setTimeout(async () => {
        const url = new URL(searchForm.action)
        url.searchParams.set('query', query)
        url.searchParams.set('suggest', '1')
        try {
            const response = await fetch(url)
            if (!response.ok) return
            const data = await response.json()
            if (version !== searchVersion) return
            for (const result of data.results) {
                const row = document.createElement('li')
                row.className = 'list-group-item'
                const link = document.createElement('a')
                link.href = result.url
                link.textContent = result.title
                row.append(link)
                suggestions.append(row)
            }
            suggestions.hidden = data.results.length === 0
        } catch (error) {
            if (version === searchVersion) console.error(error)
        }
    }, 300)
})