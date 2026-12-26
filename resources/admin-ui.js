/*
  What the admin pages do besides Django's and Grappelli's own scripts:
  side menu, quick find, light and dark, filters on phones, the bar for selected rows,
  the list of parts beside a long form.
*/
(function () {
    'use strict';

    var root = document.documentElement;

    function all(selector, inside) {
        return Array.prototype.slice.call((inside || document).querySelectorAll(selector));
    }

    function one(selector, inside) {
        return (inside || document).querySelector(selector);
    }

    // Letters without marks and in lower case, so that "bai nop" finds "Bài nộp".
    function plain(text) {
        return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase().trim();
    }

    // ---------- Light and dark ----------

    var darkDevice = window.matchMedia('(prefers-color-scheme: dark)');

    function getMode() {
        var mode = null;
        try { mode = localStorage.getItem('theme'); } catch (e) {}
        return mode === 'light' || mode === 'dark' ? mode : 'system';
    }

    function showMode() {
        var mode = getMode();
        root.classList.toggle('dark', mode === 'dark' || (mode === 'system' && darkDevice.matches));
        all('.adm-user [data-mode]').forEach(function (button) {
            button.setAttribute('aria-checked', String(button.dataset.mode === mode));
        });
    }

    all('.adm-user [data-mode]').forEach(function (button) {
        button.addEventListener('click', function () {
            try { localStorage.setItem('theme', button.dataset.mode); } catch (e) {}
            showMode();
        });
    });
    darkDevice.addEventListener('change', showMode);
    window.addEventListener('storage', function (event) {
        if (event.key === 'theme') { showMode(); }
    });
    showMode();

    // ---------- User menu ----------

    all('[data-menu]').forEach(function (menu) {
        var toggle = one('[data-menu-toggle]', menu);
        var body = one('[data-menu-body]', menu);

        function show(open) {
            body.hidden = !open;
            toggle.setAttribute('aria-expanded', String(open));
        }

        toggle.addEventListener('click', function () { show(body.hidden); });
        document.addEventListener('click', function (event) {
            if (!menu.contains(event.target)) { show(false); }
        });
        menu.addEventListener('keydown', function (event) {
            var items = all('.menu-item', body);
            var at = items.indexOf(document.activeElement);
            if (event.key === 'Escape' && !body.hidden) {
                show(false);
                toggle.focus();
            } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
                event.preventDefault();
                show(true);
                at += event.key === 'ArrowDown' ? 1 : -1;
                items[at < 0 ? items.length - 1 : at % items.length].focus();
            }
        });
        menu.addEventListener('focusout', function (event) {
            if (event.relatedTarget && !menu.contains(event.relatedTarget)) { show(false); }
        });
    });

    // ---------- Side menu ----------

    var side = one('#adm-side');

    if (side) {
        var opener = one('[data-side-open]');
        var shade = one('.adm-side__shade');
        var main = one('#grp-content');

        var showSide = function (open) {
            document.body.classList.toggle('is-side-open', open);
            opener.setAttribute('aria-expanded', String(open));
            shade.hidden = !open;
            main.inert = open;
            if (open) { one('[data-side-close]', side).focus(); }
        };

        opener.addEventListener('click', function () { showSide(true); });
        all('[data-side-close]').forEach(function (button) {
            button.addEventListener('click', function () {
                showSide(false);
                opener.focus();
            });
        });
        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && document.body.classList.contains('is-side-open') && !event.defaultPrevented) {
                showSide(false);
                opener.focus();
            }
        });
        window.matchMedia('(min-width: 1024px)').addEventListener('change', function (event) {
            if (event.matches) { showSide(false); }
        });

        all('.adm-nav__more', side).forEach(function (button) {
            button.addEventListener('click', function () {
                var open = button.parentNode.classList.toggle('is-open');
                button.setAttribute('aria-expanded', String(open));
            });
        });

        var nav = one('.adm-nav', side);
        var current = one('[aria-current]', nav);
        if (current) {
            var below = current.getBoundingClientRect().bottom - nav.getBoundingClientRect().bottom;
            if (below > 0) { nav.scrollTop += below + 60; }
        }

        findPages(one('[data-find]', side));
    }

    // ---------- Quick find ----------

    function findPages(box) {
        var input = one('input', box);
        var list = one('ul', box);
        var sentence = one('template', box).innerHTML;
        var active = 0;
        var pages = all('.adm-nav a', side).map(function (link) {
            var entry = link.closest('.adm-nav__entry');
            var parent = entry && one('.adm-nav__link', entry);
            var icon = one('i', link) || one('i', parent);
            return {
                name: one('span', link).textContent,
                plain: plain(one('span', link).textContent),
                under: parent && parent !== link ? one('span', parent).textContent : '',
                icon: icon.className,
                url: link.href,
                searchable: 'searchable' in link.dataset
            };
        });

        if (/Mac|iPhone|iPad/.test(navigator.platform)) { one('kbd', box).textContent = '⌘ K'; }

        function getChoices(text) {
            var words = plain(text);
            // 0: it is the name, 1: the name starts with it, 2: a word starts with it, 3: it is somewhere in the name
            var found = pages.map(function (page) {
                var at = page.plain.indexOf(words);
                var rank = page.plain === words ? 0 : at === 0 ? 1 : page.plain.indexOf(' ' + words) > 0 ? 2 : at > 0 ? 3 : -1;
                return { page: page, rank: rank };
            }).filter(function (item) { return item.rank >= 0; }).sort(function (a, b) { return a.rank - b.rank; });
            return found.slice(0, 6).map(function (item) {
                return { text: item.page.name, note: item.page.under, icon: item.page.icon, url: item.page.url };
            }).concat(pages.filter(function (page) { return page.searchable; }).map(function (page) {
                return {
                    text: sentence.replace('{text}', text.trim()).replace('{name}', page.name.toLowerCase()),
                    icon: 'fa-solid fa-magnifying-glass',
                    url: page.url + '?q=' + encodeURIComponent(text.trim())
                };
            }));
        }

        function mark(index) {
            var options = list.children;
            if (!options.length) { return; }
            active = (index + options.length) % options.length;
            all('[role=option]', list).forEach(function (option, at) {
                option.setAttribute('aria-selected', String(at === active));
            });
            input.setAttribute('aria-activedescendant', options[active].id);
            options[active].scrollIntoView({ block: 'nearest' });
        }

        function close() {
            list.hidden = true;
            input.setAttribute('aria-expanded', 'false');
            input.removeAttribute('aria-activedescendant');
        }

        function show() {
            if (!input.value.trim()) { close(); return; }
            list.textContent = '';
            getChoices(input.value).forEach(function (choice, at) {
                var option = document.createElement('li');
                var icon = document.createElement('i');
                var text = document.createElement('span');
                option.id = 'adm-find-' + at;
                option.setAttribute('role', 'option');
                option.dataset.url = choice.url;
                icon.className = choice.icon;
                icon.setAttribute('aria-hidden', 'true');
                text.textContent = choice.text;
                if (choice.note) {
                    var note = document.createElement('small');
                    note.textContent = choice.note;
                    text.appendChild(note);
                }
                option.appendChild(icon);
                option.appendChild(text);
                list.appendChild(option);
            });
            list.hidden = false;
            input.setAttribute('aria-expanded', 'true');
            mark(0);
        }

        input.addEventListener('input', show);
        input.addEventListener('focus', show);
        input.addEventListener('blur', close);
        input.addEventListener('keydown', function (event) {
            if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
                event.preventDefault();
                if (list.hidden) { show(); } else { mark(active + (event.key === 'ArrowDown' ? 1 : -1)); }
            } else if (event.key === 'Enter' && !list.hidden) {
                event.preventDefault();
                location.href = list.children[active].dataset.url;
            } else if (event.key === 'Escape' && !list.hidden) {
                event.preventDefault();
                close();
            }
        });
        // mousedown comes before blur, which would close the list
        list.addEventListener('mousedown', function (event) { event.preventDefault(); });
        list.addEventListener('click', function (event) {
            var option = event.target.closest('[role=option]');
            if (option) { location.href = option.dataset.url; }
        });
        list.addEventListener('mousemove', function (event) {
            var option = event.target.closest('[role=option]');
            if (option && option.getAttribute('aria-selected') !== 'true') {
                mark(Array.prototype.indexOf.call(list.children, option));
            }
        });
        document.addEventListener('keydown', function (event) {
            if ((event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey && event.key.toLowerCase() === 'k') {
                event.preventDefault();
                if (getComputedStyle(side).visibility === 'hidden') { one('[data-side-open]').click(); }
                input.focus();
                input.select();
            }
        });
    }

    // ---------- Lists ----------

    all('[data-filters]').forEach(function (button) {
        var filters = document.getElementById(button.getAttribute('aria-controls'));

        function show(open) {
            filters.classList.toggle('is-open', open);
            button.setAttribute('aria-expanded', String(open));
        }

        button.addEventListener('click', function () { show(!filters.classList.contains('is-open')); });
        show(Boolean(one('.is-on', filters)));
    });

    // A header row can only stick to the window while the table itself does not scroll sideways.
    var tables = all('.list-table');

    function fitTables() {
        tables.forEach(function (box) {
            box.classList.remove('is-fit');
            box.classList.toggle('is-fit', box.scrollWidth <= box.clientWidth + 1);
        });
    }

    if (tables.length) {
        fitTables();
        window.addEventListener('resize', fitTables);
        window.addEventListener('load', fitTables);
        if (document.fonts) { document.fonts.ready.then(fitTables); }
    }

    // Django writes "---------" for no choice
    all('.list-actions [data-empty] select').forEach(function (select) {
        if (select.options[0].value === '') { select.options[0].textContent = select.parentNode.dataset.empty; }
    });

    var bar = one('.adm-save--list');

    if (bar && one('.list-actions', bar) && !one('[name=_save]', bar)) {
        var showBar = function () {
            // Django's own script changes the boxes first
            setTimeout(function () {
                bar.classList.toggle('is-needed', Boolean(one('.action-select:checked')));
            });
        };
        document.addEventListener('change', showBar);
        document.addEventListener('click', showBar);
        window.addEventListener('pageshow', showBar);
    }

    // ---------- Fields ----------

    // Grappelli's calendar speaks English unless told otherwise. The browser knows the names of the months and days.
    var calendar = window.grp && window.grp.jQuery && window.grp.jQuery.datepicker;

    if (calendar) {
        var getNames = function (options, dates) {
            var format = new Intl.DateTimeFormat(root.lang, options);
            return dates.map(function (date) {
                var name = format.format(date);
                return name.charAt(0).toUpperCase() + name.slice(1);
            });
        };
        var months = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map(function (month) { return new Date(2023, month, 1); });
        // 1 January 2023 was a Sunday
        var days = [1, 2, 3, 4, 5, 6, 7].map(function (day) { return new Date(2023, 0, day); });

        calendar.setDefaults({
            monthNames: getNames({ month: 'long' }, months),
            dayNames: getNames({ weekday: 'long' }, days),
            dayNamesMin: getNames({ weekday: 'narrow' }, days),
            firstDay: 1,
            currentText: document.body.dataset.today,
            closeText: document.body.dataset.done,
            nextText: document.body.dataset.next,
            prevText: document.body.dataset.previous
        });
    }

    [window.jQuery, window.django && window.django.jQuery].forEach(function ($, at, versions) {
        if (!$ || versions.indexOf($) !== at) { return; }

        // Select2 forgets to put the cursor in its search box
        $(document).on('select2:open', function () {
            var input = one('.select2-container--open .select2-search--dropdown .select2-search__field');
            if (input) { input.focus(); }
        });

        // A new row is announced twice: to jQuery with the row, and as a plain event without it.
        // The scripts of the text editors only know the first kind and stop with an error at the second.
        $.event.special['formset:added'] = {
            handle: function (event, row) {
                if (row) { return event.handleObj.handler.apply(this, arguments); }
            }
        };
    });

    // ---------- Links that ask first ----------

    document.addEventListener('click', function (event) {
        var link = event.target.closest('[data-confirm]');
        if (link && !window.confirm(link.dataset.confirm)) { event.preventDefault(); }
    });

    // ---------- Buttons that do something at once ----------

    // They are not links: whoever only opens the address, or loads it as a picture, must not set it off
    document.addEventListener('click', function (event) {
        var button = event.target.closest('[data-post]');
        if (!button || event.defaultPrevented) { return; }
        var form = document.createElement('form');
        var token = document.createElement('input');
        form.method = 'post';
        form.action = button.dataset.post;
        token.type = 'hidden';
        token.name = 'csrfmiddlewaretoken';
        token.value = document.body.dataset.csrf;
        form.appendChild(token);
        document.body.appendChild(form);
        form.submit();
    });

    // ---------- Buttons beside a field ----------

    function addButton(input, text) {
        var line = document.createElement('div');
        var button = document.createElement('button');
        line.className = 'field-with-button';
        button.type = 'button';
        button.className = 'btn-secondary';
        button.textContent = text;
        input.parentNode.insertBefore(line, input);
        line.appendChild(input);
        line.appendChild(button);
        return button;
    }

    all('[data-secret]').forEach(function (input) {
        var button = addButton(input, input.dataset.show);
        button.addEventListener('click', function () {
            var hidden = input.classList.toggle('is-secret');
            button.textContent = hidden ? input.dataset.show : input.dataset.hide;
        });
    });

    // The chats that a Telegram bot has heard from, to pick the one that gets the backups
    all('[data-find-chat]').forEach(function (input) {
        var button = addButton(input, input.dataset.findChat);
        var answer = document.createElement('div');
        answer.className = 'found-chats';
        answer.setAttribute('role', 'status');
        input.parentNode.parentNode.insertBefore(answer, input.parentNode.nextSibling);

        function show(found) {
            button.disabled = false;
            answer.textContent = found.problem || '';
            (found.chats || []).forEach(function (chat) {
                var pick = document.createElement('button');
                pick.type = 'button';
                pick.className = 'btn-secondary btn-small';
                pick.textContent = chat.name;
                pick.addEventListener('click', function () {
                    input.value = chat.id;
                    all('button', answer).forEach(function (other) {
                        other.setAttribute('aria-pressed', String(other === pick));
                    });
                });
                answer.appendChild(pick);
            });
        }

        button.addEventListener('click', function () {
            var body = new FormData();
            ['csrfmiddlewaretoken', 'bot_token'].forEach(function (name) {
                body.append(name, input.form.elements[name].value);
            });
            button.disabled = true;
            answer.textContent = '';
            fetch(input.dataset.url, { method: 'POST', body: body })
                .then(function (response) { return response.json(); })
                .catch(function () { return { problem: input.dataset.failed }; })
                .then(show);
        });
    });

    // ---------- Database ----------

    var findTable = one('[data-find-table]');

    if (findTable) {
        var tableRows = all('[data-table]').map(function (row) { return { row: row, name: plain(row.dataset.table) }; });
        var showTables = function () {
            var words = plain(findTable.value).split(/\s+/);
            var found = false;
            tableRows.forEach(function (table) {
                var fits = words.every(function (word) { return table.name.indexOf(word) !== -1; });
                table.row.hidden = !fits;
                found = found || fits;
            });
            all('[data-tables]').forEach(function (group) {
                group.hidden = !one('[data-table]:not([hidden])', group);
                if (group.tagName === 'DETAILS' && words[0]) { group.open = true; }
            });
            one('[data-no-table]').hidden = found;
        };
        findTable.addEventListener('input', showTables);
        findTable.addEventListener('keydown', function (event) {
            var first = one('[data-table]:not([hidden]) a');
            if (event.key === 'Enter' && findTable.value.trim() && first) { first.click(); }
        });
        showTables();
    }

    // The value of a filter such as "is NULL" stays empty
    all('[data-db-filter]').forEach(function (form) {
        var operator = form.elements.o[form.elements.o.length - 1] || form.elements.o;
        var value = form.elements.v[form.elements.v.length - 1] || form.elements.v;
        // Without other filters, elements.o is the select itself, whose items are its options
        if (operator.tagName === 'OPTION') { operator = form.elements.o; }
        var showValue = function () {
            value.hidden = 'noValue' in operator.options[operator.selectedIndex].dataset;
            if (value.hidden) { value.value = ''; }
        };
        operator.addEventListener('change', showValue);
        showValue();
    });

    all('[data-reveal]').forEach(function (button) {
        var cover = button.textContent;
        button.addEventListener('click', function () {
            button.textContent = button.textContent === cover ? button.dataset.reveal : cover;
        });
    });

    all('[data-nullable]').forEach(function (field) {
        var box = one('.db-field__null input', field);
        var value = one('[name^="v-"]', field);
        var showNull = function () { field.classList.toggle('is-null', box.checked); };
        box.addEventListener('change', showNull);
        // Whoever types a value does not mean NULL any more
        ['input', 'change'].forEach(function (name) {
            value.addEventListener(name, function () {
                box.checked = false;
                showNull();
            });
        });
        showNull();
    });

    all('[data-db-chosen]').forEach(function (bar) {
        var boxes = all('.action-select', bar.closest('form'));
        var ticks = one('[data-tick-all]', bar.closest('form'));
        var showChosen = function () {
            var chosen = boxes.filter(function (box) { return box.checked; }).length;
            boxes.forEach(function (box) { box.closest('tr').classList.toggle('grp-selected', box.checked); });
            bar.classList.toggle('is-needed', chosen > 0);
            one('[data-chosen-count]', bar).textContent = chosen;
            ticks.checked = chosen === boxes.length;
            ticks.indeterminate = chosen > 0 && chosen < boxes.length;
        };
        ticks.addEventListener('change', function () {
            boxes.forEach(function (box) { box.checked = ticks.checked; });
            showChosen();
        });
        boxes.forEach(function (box) { box.addEventListener('change', showChosen); });
        window.addEventListener('pageshow', showChosen);
        showChosen();
    });

    var sql = document.getElementById('db-sql');

    if (sql) {
        sql.addEventListener('keydown', function (event) {
            if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
                event.preventDefault();
                sql.form.requestSubmit(one('.btn-primary', sql.form));
            }
        });
        if (document.activeElement === sql) { sql.setSelectionRange(sql.value.length, sql.value.length); }
    }

    // ---------- Theme samples ----------

    var samples = all('.theme-card__sample iframe');

    if (samples.length) {
        var sampleButtons = all('[data-sample-mode]');
        // Opens in the mode the admin is using
        var sampleDark = root.classList.contains('dark');

        var paintSample = function (frame) {
            frame.contentDocument.documentElement.classList.toggle('dark', sampleDark);
        };
        var paintSamples = function (dark) {
            sampleDark = dark;
            samples.forEach(paintSample);
            sampleButtons.forEach(function (button) {
                button.setAttribute('aria-pressed', String((button.dataset.sampleMode === 'dark') === dark));
            });
        };
        var fitSamples = function () {
            samples.forEach(function (frame) {
                frame.style.transform = 'scale(' + frame.parentNode.clientWidth / 1280 + ')';
            });
        };

        samples.forEach(function (frame) {
            frame.addEventListener('load', function () { paintSample(frame); });
        });
        sampleButtons.forEach(function (button) {
            button.addEventListener('click', function () { paintSamples(button.dataset.sampleMode === 'dark'); });
        });
        window.addEventListener('resize', fitSamples);
        fitSamples();
        paintSamples(sampleDark);
    }

    // ---------- The parts of a long form ----------

    var index = one('[data-form-parts]');

    if (index) {
        var parts = all('.form-page__main > .form-card').map(function (card, at) {
            var heading = one('.section-heading', card);
            if (!card.id) { card.id = 'form-part-' + at; }
            return { card: card, name: heading ? heading.textContent.trim() : at === 0 ? index.dataset.first : '' };
        }).filter(function (part) { return part.name; });

        if (parts.length > 2) {
            parts.forEach(function (part) {
                var item = document.createElement('li');
                part.link = document.createElement('a');
                part.link.href = '#' + part.card.id;
                part.link.textContent = part.name;
                if (one('.errorlist', part.card)) { part.link.className = 'has-errors'; }
                part.link.addEventListener('click', function () {
                    if (part.card.classList.contains('grp-closed')) { one('.grp-collapse-handler', part.card).click(); }
                });
                item.appendChild(part.link);
                one('ol', index).appendChild(item);
            });
            index.hidden = false;
            index.parentNode.classList.add('has-parts');

            var waiting = false;
            var showPart = function () {
                waiting = false;
                var here = parts[0];
                parts.forEach(function (part) {
                    if (window.scrollY > 40 && part.card.getBoundingClientRect().top < window.innerHeight / 3) { here = part; }
                });
                if (window.scrollY > 40 && window.innerHeight + window.scrollY >= root.scrollHeight - 4) {
                    here = parts[parts.length - 1];
                }
                parts.forEach(function (part) {
                    if (part === here) {
                        part.link.setAttribute('aria-current', 'true');
                    } else {
                        part.link.removeAttribute('aria-current');
                    }
                });
            };
            window.addEventListener('scroll', function () {
                if (!waiting) {
                    waiting = true;
                    requestAnimationFrame(showPart);
                }
            }, { passive: true });
            showPart();
        }
    }
})();
