# Czysty skrypt do naprawy potwierdzenia płatności

with open('upload.html', 'r') as f:
    lines = f.readlines()

# 1. Znajdź i zamień checkbox label - dodaj kontener email
for i, line in enumerate(lines):
    if 'Wyślij potwierdzenie płatności</span>' in line and '</label>' in line:
        # Dodaj kontener po label
        lines[i] = line.rstrip() + '\n'
        lines.insert(i+1, '                <div id="potwierdzenieEmailContainer" style="display: none; margin-left: 22px; margin-top: 8px;">\n')
        lines.insert(i+2, '                    <input type="email" id="potwierdzenieEmail"\n')
        lines.insert(i+3, '                           placeholder="Email do potwierdzenia (np. kontrahent@firma.pl)"\n')
        lines.insert(i+4, '                           onblur="document.getElementById(\'potwierdzenie\').value = this.value"\n')
        lines.insert(i+5, '                           style="font-size: 12px; padding: 5px 8px; border: 1px solid #d1d5db; border-radius: 4px; width: 280px;">\n')
        lines.insert(i+6, '                </div>\n')
        print(f'Dodano kontener email po linii {i+1}')
        break

# 2. Usuń modal HTML (id="potwierdzenieModal")
modal_start = None
modal_end = None
for i, line in enumerate(lines):
    if 'id="potwierdzenieModal"' in line:
        modal_start = i
    if modal_start is not None and '</div>' in line:
        # Sprawdź czy to koniec modala
        div_count = 0
        for j in range(modal_start, i+1):
            div_count += lines[j].count('<div')
            div_count -= lines[j].count('</div>')
        if div_count == 0:
            modal_end = i
            break

if modal_start is not None and modal_end is not None:
    del lines[modal_start:modal_end+1]
    print(f'Usunięto modal (linie {modal_start+1} do {modal_end+1})')

# 3. Zamień funkcję handlePotwierdzenieChange
for i, line in enumerate(lines):
    if 'function handlePotwierdzenieChange()' in line:
        # Znajdź koniec funkcji
        brace_count = 0
        func_start = i
        for j in range(i, len(lines)):
            brace_count += lines[j].count('{')
            brace_count -= lines[j].count('}')
            if brace_count == 0 and '}' in lines[j]:
                func_end = j
                break
        
        # Zamień całą funkcję
        new_func = [
            '        function handlePotwierdzenieChange() {\n',
            '            const checkbox = document.getElementById("potwierdzenieCheckbox");\n',
            '            const emailContainer = document.getElementById("potwierdzenieEmailContainer");\n',
            '            const emailInput = document.getElementById("potwierdzenieEmail");\n',
            '            \n',
            '            if (checkbox.checked) {\n',
            '                emailContainer.style.display = "block";\n',
            '                setTimeout(() => emailInput.focus(), 100);\n',
            '            } else {\n',
            '                emailContainer.style.display = "none";\n',
            '                emailInput.value = "";\n',
            '                document.getElementById("potwierdzenie").value = "";\n',
            '            }\n',
            '        }\n'
        ]
        
        lines[func_start:func_end+1] = new_func
        print(f'Zaktualizowano funkcję handlePotwierdzenieChange')
        break

# 4. Usuń funkcję savePotwierdzenieEmail
for i, line in enumerate(lines):
    if 'function savePotwierdzenieEmail()' in line:
        # Znajdź koniec funkcji
        brace_count = 0
        func_start = i
        for j in range(i, len(lines)):
            brace_count += lines[j].count('{')
            brace_count -= lines[j].count('}')
            if brace_count == 0 and '}' in lines[j]:
                func_end = j
                break
        
        del lines[func_start:func_end+1]
        print(f'Usunięto funkcję savePotwierdzenieEmail')
        break

# Zapisz
with open('upload.html', 'w') as f:
    f.writelines(lines)

print('Zakończono naprawę\!')
