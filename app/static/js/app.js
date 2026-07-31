/* Wishlist, "Load more" and the trailer.
 *
 * The site works fine without this file -- the pages come rendered from the
 * server, and "See all" and the pagination cover the same ground. This just
 * saves the reloads.
 */
(function () {
  "use strict";

  var toastEl = document.querySelector("[data-toast]");
  var toastTimer;

  function toast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.add("is-visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toastEl.classList.remove("is-visible");
    }, 2600);
  }

  function json(url, options) {
    options = options || {};
    options.credentials = "same-origin";
    return fetch(url, options).then(function (response) {
      if (!response.ok) throw new Error("Request failed");
      return response.json();
    });
  }

  /* --- Wishlist --------------------------------------------------- */

  function setButtonState(button, active) {
    var title = button.dataset.title || "This title";
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", active ? "true" : "false");

    var label = button.querySelector("[data-wish-label]");
    if (label) {
      label.textContent = active ? "On your wishlist" : "Add to wishlist";
    } else {
      // Card buttons are icon-only, so the state has to live in the label.
      button.setAttribute(
        "aria-label",
        (active ? "Remove " + title + " from wishlist" : "Add " + title + " to wishlist")
      );
    }
  }

  // On the wishlist page an unhearted title leaves the DOM, so the list stays
  // truthful without a reload.
  function removeFromWishlistPage(button) {
    var grid = document.querySelector("[data-wishlist-grid]");
    var card = button.closest(".card");
    if (!grid || !card) return;

    card.classList.add("is-leaving");
    setTimeout(function () {
      card.remove();
      var left = grid.querySelectorAll(".card").length;
      var total = document.querySelector("[data-wishlist-total]");
      if (total) total.textContent = left + (left === 1 ? " title saved" : " titles saved");
      if (left === 0) {
        grid.hidden = true;
        var empty = document.querySelector("[data-wishlist-empty]");
        if (empty) empty.hidden = false;
      }
    }, 280);
  }

  function onWishClick(button) {
    if (button.classList.contains("is-busy")) return;
    button.classList.add("is-busy");

    json("/api/wishlist/toggle", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ media_type: button.dataset.mediaType, id: button.dataset.id }),
    })
      .then(function (data) {
        document.querySelectorAll("[data-wishlist-count]").forEach(function (badge) {
          badge.textContent = data.count;
          badge.hidden = data.count === 0;
        });

        // The same title can appear in several rows; all its hearts follow.
        var twins = document.querySelectorAll(
          '[data-wish][data-media-type="' + button.dataset.mediaType + '"][data-id="' + button.dataset.id + '"]'
        );
        twins.forEach(function (twin) {
          setButtonState(twin, data.in_wishlist);
        });

        toast(
          (button.dataset.title || "Title") +
            (data.in_wishlist ? " added to your wishlist" : " removed from your wishlist")
        );
        if (!data.in_wishlist) removeFromWishlistPage(button);
      })
      .catch(function () {
        toast("Could not update the wishlist. Please try again.");
      })
      .then(function () {
        button.classList.remove("is-busy");
      });
  }

  /* --- Load more --------------------------------------------------- */

  function onLoadMore(button) {
    if (button.disabled) return;
    var text = button.textContent;
    button.disabled = true;
    button.textContent = "Loading…";

    var url =
      "/api/genre/" + button.dataset.mediaType + "/" + button.dataset.genreId +
      "/items?offset=" + button.dataset.offset + "&limit=" + button.dataset.limit;

    json(url)
      .then(function (data) {
        var grid = button.closest(".genre-row").querySelector("[data-row-grid]");
        if (data.html) grid.insertAdjacentHTML("beforeend", data.html);
        button.dataset.offset = data.next_offset;
        if (!data.has_more || data.count === 0) button.hidden = true;
      })
      .catch(function () {
        toast("Could not load more titles right now.");
      })
      .then(function () {
        button.disabled = false;
        button.textContent = text;
      });
  }

  /* --- Trailer ------------------------------------------------------ */

  // Nothing is loaded from YouTube until the visitor asks for it.
  function playTrailer(frame) {
    if (!frame || !frame.dataset.trailer) return;
    var iframe = document.createElement("iframe");
    iframe.src =
      "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(frame.dataset.trailer) +
      "?autoplay=1&rel=0";
    iframe.title = "Trailer";
    iframe.allow = "accelerometer; autoplay; encrypted-media; picture-in-picture";
    iframe.allowFullscreen = true;
    frame.innerHTML = "";
    frame.appendChild(iframe);
  }

  /* --- Wiring ------------------------------------------------------- */

  // Delegated, so it also covers cards added later by "Load more".
  document.addEventListener("click", function (event) {
    var wish = event.target.closest("[data-wish]");
    if (wish) {
      event.preventDefault();
      return onWishClick(wish);
    }
    var more = event.target.closest("[data-load-more]");
    if (more) return onLoadMore(more);

    var play = event.target.closest(".trailer-play");
    if (play) playTrailer(play.closest("[data-trailer]"));
  });

  // Rendered hidden, revealed here -- nobody sees a button that cannot work.
  document.querySelectorAll("[data-load-more]").forEach(function (button) {
    button.hidden = false;
  });
})();
