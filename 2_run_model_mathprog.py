import os, os.path
import time
import re
import csv
import openpyxl
import linecache
from copy import deepcopy
import gc


# ─────────────────────────────────────────────────────────────
# EDIT THIS LIST to control which scenarios are processed
# ─────────────────────────────────────────────────────────────
SCENARIOS = [
    'BAU_RAC',
    'KIG',
    'ACC',
    'FOS',
]

model_to_run = 'energy'


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────
def set_txt_list(sce):
    txt_list_raw = os.listdir('./2_Model/' + sce + '/')
    txt_list = [e for e in txt_list_raw if '.txt' in e and model_to_run in e and '_output' not in e]
    structural_list = ['STRUCTURE_OSEMOSYS_CR_ENERGY.xlsx'] * len(txt_list)
    return txt_list, structural_list


def data_processor(case, sce, txt_list, structural_list):
    table1 = openpyxl.load_workbook('0_Ref/' + str(structural_list[case]), data_only=True)
    print('$$$$$$')
    print(str(structural_list[case]))
    print('$$$$$$')
    sheet_sets_structure   = table1.worksheets[0]
    sheet_params_structure = table1.worksheets[1]
    sheet_vars_structure   = table1.worksheets[2]

    # --- SETS STRUCTURE ---
    S_DICT_sets_structure = {'set': [], 'initial': [], 'number_of_elements': [], 'elements_list': []}
    for col in range(1, 11 + 1):
        S_DICT_sets_structure['set'].append(sheet_sets_structure.cell(row=1, column=col + 1).value)
        S_DICT_sets_structure['initial'].append(sheet_sets_structure.cell(row=2, column=col + 1).value)
        num_val = sheet_sets_structure.cell(row=3, column=col + 1).value
        element_number = int(num_val) if num_val is not None else 0
        S_DICT_sets_structure['number_of_elements'].append(element_number)
        this_elements_list = []
        if element_number > 0:
            for n in range(1, element_number + 1):
                this_elements_list.append(sheet_sets_structure.cell(row=3 + n, column=col + 1).value)
        S_DICT_sets_structure['elements_list'].append(this_elements_list)

    # --- PARAMS STRUCTURE ---
    S_DICT_params_structure = {'category': [], 'parameter': [], 'number_of_elements': [], 'index_list': []}
    param_category_list = []
    for col in range(1, 30 + 1):
        cat_val = sheet_params_structure.cell(row=1, column=col + 1).value
        if cat_val is not None and str(cat_val) != '':
            param_category_list.append(cat_val)
        S_DICT_params_structure['category'].append(param_category_list[-1])
        S_DICT_params_structure['parameter'].append(sheet_params_structure.cell(row=2, column=col + 1).value)
        num_val = sheet_params_structure.cell(row=3, column=col + 1).value
        index_number = int(num_val) if num_val is not None else 0
        S_DICT_params_structure['number_of_elements'].append(index_number)
        this_index_list = []
        for n in range(1, index_number + 1):
            this_index_list.append(sheet_params_structure.cell(row=3 + n, column=col + 1).value)
        S_DICT_params_structure['index_list'].append(this_index_list)

    # --- VARS STRUCTURE ---
    S_DICT_vars_structure = {'category': [], 'variable': [], 'number_of_elements': [], 'index_list': []}
    var_category_list = []
    for col in range(1, 43 + 1):
        cat_val = sheet_vars_structure.cell(row=1, column=col + 1).value
        if cat_val is not None and str(cat_val) != '':
            var_category_list.append(cat_val)
        S_DICT_vars_structure['category'].append(var_category_list[-1])
        S_DICT_vars_structure['variable'].append(sheet_vars_structure.cell(row=2, column=col + 1).value)
        num_val = sheet_vars_structure.cell(row=3, column=col + 1).value
        index_number = int(num_val) if num_val is not None else 0
        S_DICT_vars_structure['number_of_elements'].append(index_number)
        this_index_list = []
        for n in range(1, index_number + 1):
            this_index_list.append(sheet_vars_structure.cell(row=3 + n, column=col + 1).value)
        S_DICT_vars_structure['index_list'].append(this_index_list)

    all_vars = S_DICT_vars_structure['variable']
    all_vars_output_dict = [{} for e in range(len(txt_list))]

    output_header = ['Run.ID', 'Fuel', 'Fuel.DESCRIPTION', 'Technology', 'Technology.DESCRIPTION',
                     'Emission', 'Emission.DESCRIPTION', 'Year']
    for v in range(len(all_vars)):
        output_header.append(all_vars[v])

    vars_as_appear = []
    case_name = txt_list[case].replace('.txt', '')
    data_name = './2_Model/' + sce + '/' + str(case_name) + '_output.txt'
    print(data_name)

    string_ini = ' No. Column name  St   Activity     Lower bound   Upper bound    Marginal'
    string_end = 'Karush-Kuhn-Tucker'

    file_data_output = open('./2_Model/' + sce + '/data_energy_output.txt', 'r')
    index1 = 0
    index2 = 0
    ini_line = None
    end_line = None
    for line in file_data_output:
        index1 += 1
        index2 += 1
        if string_ini in line:
            ini_line = index1 + 2
        if string_end in line:
            end_line = index2 - 1
    file_data_output.close()

    if ini_line is None or end_line is None:
        print(f'Warning: Could not find proper start/end markers in {data_name}')
        print(f'ini_line: {ini_line}, end_line: {end_line}')
        return

    for n in range(ini_line, end_line, 2):
        structure_line_raw  = linecache.getline(data_name, n)
        structure_list_raw  = structure_line_raw.split(' ')
        structure_list_raw_2 = [s_line for s_line in structure_list_raw if s_line != '']

        if len(structure_list_raw_2) < 2:
            continue

        structure_line = structure_list_raw_2[1]
        structure_list = structure_line.split('[')

        if len(structure_list) < 2:
            continue

        the_variable = structure_list[0]

        if the_variable in all_vars:
            set_list = structure_list[1].replace(']', '').replace('\n', '').split(',')
            index = S_DICT_vars_structure['variable'].index(the_variable)
            this_variable_indices = S_DICT_vars_structure['index_list'][index]

            if 'y' in this_variable_indices:
                data_line = linecache.getline(data_name, n + 1)
                data_line_list_raw = data_line.split(' ')
                data_line_list = [data_cell for data_cell in data_line_list_raw if data_cell != '']
                useful_data_cell = data_line_list[1]

                if useful_data_cell != '0':
                    if the_variable not in vars_as_appear:
                        vars_as_appear.append(the_variable)
                        all_vars_output_dict[case].update({the_variable: {}})
                        all_vars_output_dict[case][the_variable].update({the_variable: []})
                        for n in range(len(this_variable_indices)):
                            all_vars_output_dict[case][the_variable].update({this_variable_indices[n]: []})
                    this_variable = vars_as_appear[-1]
                    all_vars_output_dict[case][this_variable][this_variable].append(useful_data_cell)
                    for n in range(len(this_variable_indices)):
                        all_vars_output_dict[case][the_variable][this_variable_indices[n]].append(set_list[n])

            elif 'y' not in this_variable_indices:
                data_line = linecache.getline(data_name, n + 1)
                data_line_list_raw = data_line.split(' ')
                data_line_list = [data_cell for data_cell in data_line_list_raw if data_cell != '']
                useful_data_cell = data_line_list[1]

                if useful_data_cell != '0':
                    if the_variable not in vars_as_appear:
                        vars_as_appear.append(the_variable)
                        all_vars_output_dict[case].update({the_variable: {}})
                        all_vars_output_dict[case][the_variable].update({the_variable: []})
                        for n in range(len(this_variable_indices)):
                            all_vars_output_dict[case][the_variable].update({this_variable_indices[n]: []})
                    this_variable = vars_as_appear[-1]
                    all_vars_output_dict[case][this_variable][this_variable].append(useful_data_cell)
                    for n in range(len(this_variable_indices)):
                        all_vars_output_dict[case][the_variable][this_variable_indices[n]].append(set_list[n])

    linecache.clearcache()

    output_adress  = './2_Model'
    combination_list = []
    data_row_list    = []

    for var in range(len(vars_as_appear)):
        this_variable   = vars_as_appear[var]
        this_var_dict   = all_vars_output_dict[case][this_variable]
        index           = S_DICT_vars_structure['variable'].index(this_variable)
        this_variable_indices = S_DICT_vars_structure['index_list'][index]

        for k in range(len(this_var_dict[this_variable])):
            this_combination = []
            this_combination.append(this_var_dict['f'][k] if 'f' in this_variable_indices else '')
            this_combination.append(this_var_dict['t'][k] if 't' in this_variable_indices else '')
            this_combination.append(this_var_dict['e'][k] if 'e' in this_variable_indices else '')
            this_combination.append('')  # l slot
            this_combination.append(this_var_dict['y'][k] if 'y' in this_variable_indices else '')

            if this_combination not in combination_list:
                combination_list.append(this_combination)
                data_row = ['' for n in range(len(output_header))]
                data_row[0] = sce
                data_row[1] = this_combination[0]
                data_row[3] = this_combination[1]
                data_row[5] = this_combination[2]
                data_row[7] = this_combination[4]
                var_position_index = output_header.index(this_variable)
                data_row[var_position_index] = this_var_dict[this_variable][k]
                data_row_list.append(data_row)
            else:
                ref_index = combination_list.index(this_combination)
                this_data_row = deepcopy(data_row_list[ref_index])
                var_position_index = output_header.index(this_variable)
                if 'l' in this_variable_indices:
                    if str(this_data_row[var_position_index]) != '' and str(this_var_dict[this_variable][k]) != '' and ('Rate' not in this_variable):
                        this_data_row[var_position_index] = str(float(this_data_row[var_position_index]) + float(this_var_dict[this_variable][k]))
                    elif str(this_data_row[var_position_index]) == '' and str(this_var_dict[this_variable][k]) != '':
                        this_data_row[var_position_index] = str(float(this_var_dict[this_variable][k]))
                else:
                    this_data_row[var_position_index] = this_var_dict[this_variable][k]
                data_row_list[ref_index] = deepcopy(this_data_row)

    non_year_combination_list       = []
    non_year_combination_list_years = []
    for n in range(len(combination_list)):
        this_combination = combination_list[n]
        this_non_year_combination = [this_combination[0], this_combination[1], this_combination[2]]
        if this_combination[4] != '' and this_non_year_combination not in non_year_combination_list:
            non_year_combination_list.append(this_non_year_combination)
            non_year_combination_list_years.append([this_combination[4]])
        elif this_combination[4] != '' and this_non_year_combination in non_year_combination_list:
            non_year_combination_list_years[non_year_combination_list.index(this_non_year_combination)].append(this_combination[4])

    complete_years = [str(a_year) for a_year in range(2015, 2050 + 1, 1)]

    for n in range(len(non_year_combination_list)):
        if len(non_year_combination_list_years[n]) != len(complete_years):
            this_existing_combination = non_year_combination_list[n]
            this_existing_combination.append('')
            this_existing_combination.append(non_year_combination_list_years[n][0])
            ref_index = combination_list.index(this_existing_combination)
            this_existing_data_row = deepcopy(data_row_list[ref_index])

            for n2 in range(len(complete_years)):
                if complete_years[n2] not in non_year_combination_list_years[n]:
                    data_row = ['' for n in range(len(output_header))]
                    data_row[0] = sce
                    data_row[1] = non_year_combination_list[n][0]
                    data_row[3] = non_year_combination_list[n][1]
                    data_row[5] = non_year_combination_list[n][2]
                    data_row[7] = complete_years[n2]

                    for n3 in range(len(vars_as_appear)):
                        this_variable = vars_as_appear[n3]
                        this_var_dict = all_vars_output_dict[case][this_variable]
                        index = S_DICT_vars_structure['variable'].index(this_variable)
                        this_variable_indices = S_DICT_vars_structure['index_list'][index]
                        var_position_index = output_header.index(this_variable)
                        print_true = False
                        if 'f' in this_variable_indices and str(non_year_combination_list[n][0]) != '':
                            print_true = True
                        if 't' in this_variable_indices and str(non_year_combination_list[n][1]) != '':
                            print_true = True
                        if 'e' in this_variable_indices and str(non_year_combination_list[n][2]) != '':
                            print_true = True
                        if 'y' in this_variable_indices and str(this_existing_data_row[var_position_index]) != '' and print_true:
                            data_row[var_position_index] = '0'
                    data_row_list.append(data_row)

    with open(output_adress + '/' + sce + '/' + case_name + '_' + sce + '_Output.csv', 'w', newline='') as csvfile:
        csvwriter = csv.writer(csvfile, delimiter=',', quotechar='|', quoting=csv.QUOTE_MINIMAL)
        csvwriter.writerow(output_header)
        for n in range(len(data_row_list)):
            csvwriter.writerow(data_row_list[n])

    gc.collect(generation=2)
    time.sleep(0.05)


def main_executer(n1, sce, txt_list, structural_list):
    file_aboslute_address = os.path.abspath('2_run_model_mathprog.py')
    file_adress = re.escape(file_aboslute_address.replace('2_run_model_mathprog.py', '')).replace('\:', ':')

    print('$$')
    print(txt_list)
    print('$$')
    data_file = file_adress + r'2_Model\\' + sce + '\\' + str(txt_list[n1])

    str1 = 'start /B start cmd.exe @cmd /k cd ' + file_adress
    output_file = data_file.replace('.txt', '') + '_output' + '.txt'
    str2 = 'glpsol -m Long_Model.txt -d ' + str(data_file) + ' -o ' + str(output_file)
    os.system(str1 and str2)
    time.sleep(1)

    print('I finished this run, now I will process')
    data_processor(n1, sce, txt_list, structural_list)


# ─────────────────────────────────────────────────────────────
# MAIN — loop over all scenarios
# ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    for sce in SCENARIOS:
        print(f'\n{"="*60}')
        print(f'  Running model for scenario: {sce}')
        print(f'{"="*60}')

        txt_list, structural_list = set_txt_list(sce)

        for n1 in range(len(txt_list)):
            main_executer(n1, sce, txt_list, structural_list)

    print(f'\n{"="*60}')
    print(f'  All scenarios complete: {SCENARIOS}')
    print(f'{"="*60}')