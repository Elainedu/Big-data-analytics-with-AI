/**
 * paginathing – lightweight jQuery pagination plugin (Bootstrap 4 compatible)
 * Replaces the missing original paginating.js dependency.
 */
(function ($) {
  $.fn.paginathing = function (options) {
    var defaults = {
      perPage: 5,
      insertAfter: null,
      limitPagination: 5,
      pageNumbers: true,
      prevNext: true,
      firstLast: false,
      prevText: '&laquo;',
      nextText: '&raquo;',
      firstText: 'First',
      lastText: 'Last',
      containerClass: 'pagination-container',
      ulClass: 'pagination',
      liClass: 'page-item',
      activeClass: 'active',
      disabledClass: 'disabled',
    };
    var opts = $.extend({}, defaults, options);

    return this.each(function () {
      var $list = $(this);
      var $items = $list.children();
      var total = $items.length;
      if (total === 0) return;

      var perPage = opts.perPage;
      var totalPages = Math.ceil(total / perPage);
      var currentPage = 1;

      // Determine where to insert the pagination nav
      var $insertAfter = opts.insertAfter ? $(opts.insertAfter) : $list;

      // Remove any existing pagination for this list
      $('.' + opts.containerClass).remove();

      var $container = $('<div>').addClass(opts.containerClass);
      var $nav = $('<nav>').attr('aria-label', 'Page navigation');
      var $ul = $('<ul>').addClass(opts.ulClass);
      $nav.append($ul);
      $container.append($nav);
      $insertAfter.after($container);

      function showPage(page) {
        currentPage = page;
        $items.hide();
        var start = (page - 1) * perPage;
        $items.slice(start, start + perPage).show();
        renderPagination();
      }

      function renderPagination() {
        $ul.empty();

        function makeLi(text, page, disabled, active) {
          var $li = $('<li>').addClass('page-item ' + opts.liClass);
          if (disabled) $li.addClass(opts.disabledClass);
          if (active)   $li.addClass(opts.activeClass);
          var $a = $('<a>').addClass('page-link').html(text).attr('href', '#');
          if (!disabled && !active) {
            $a.on('click', function (e) {
              e.preventDefault();
              showPage(page);
            });
          }
          $li.append($a);
          return $li;
        }

        // First
        if (opts.firstLast) {
          $ul.append(makeLi(opts.firstText, 1, currentPage === 1));
        }
        // Prev
        if (opts.prevNext) {
          $ul.append(makeLi(opts.prevText, currentPage - 1, currentPage === 1));
        }

        // Page numbers
        if (opts.pageNumbers) {
          var limit = opts.limitPagination || totalPages;
          var half  = Math.floor(limit / 2);
          var start = Math.max(1, currentPage - half);
          var end   = Math.min(totalPages, start + limit - 1);
          if (end - start < limit - 1) start = Math.max(1, end - limit + 1);

          for (var p = start; p <= end; p++) {
            $ul.append(makeLi(p, p, false, p === currentPage));
          }
        }

        // Next
        if (opts.prevNext) {
          $ul.append(makeLi(opts.nextText, currentPage + 1, currentPage === totalPages));
        }
        // Last
        if (opts.firstLast) {
          $ul.append(makeLi(opts.lastText, totalPages, currentPage === totalPages));
        }
      }

      showPage(1);
    });
  };
}(jQuery));
