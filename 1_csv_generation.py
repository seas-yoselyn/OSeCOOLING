import os
import pandas as pd
import openpyxl
from copy import deepcopy
from multiprocessing import Pool
import time

# ─────────────────────────────────────────────────────────────
# EDIT THIS LIST to control which scenarios are processed
# ─────────────────────────────────────────────────────────────
SCENARIOS = [
    'BAU_RAC',
    'KIG',
    'ACC',
    'FOS'
]

# Sheets to read from every scenario workbook
SHEETS_LIST = [
    'AvailabilityFactor',
    'CapacityFactor',
    'CapacityToActivityUnit',
    'CapitalCost',
    'EmissionActivityRatio',
    'EmissionsPenalty',
    'FixedCost',
    'InputActivityRatio',
    'OperationalLife',
    'OutputActivityRatio',
    'ResidualCapacity',
    'SpecifiedAnnualDemand',
    'SpecifiedDemandProfile',
    'TotalAnnualMaxCapacity',
    'TotalTechnologyAnnualActivityLo',
    'TotalTechnologyAnnualActivityUp',
    'VariableCost',
    'YearSplit',
    'AnnualEmissionLimit',
    'TotalAnnualMaxCapacityInvestmen',
]

file_table1 = './0_Ref/STRUCTURE_OSEMOSYS_CR_ENERGY.xlsx'
file_txt    = './0_Ref/data_energy.txt'


# ─────────────────────────────────────────────────────────────
# Helper: parse data_energy.txt (unchanged from original)
# ─────────────────────────────────────────────────────────────
def listing_momani_input(data_lines, S_DICT_params_structure, S_DICT_sets_structure):
    list_set = []
    list_set_elements = []
    list_param = []
    list_param_default_value = []
    list_param_elements = []

    for n in range(len(data_lines)):
        if 'set ' in data_lines[n]:
            this_line = data_lines[n].replace('\n', '').split(':=')
            this_set = this_line[0].replace('set', '').replace(' ', '')
            list_set.append(this_set)
            these_elements = this_line[1].split(' ')
            these_elements.remove(';')
            these_elements.remove('')
            list_set_elements.append(these_elements)

        if 'param' in data_lines[n]:
            this_line = data_lines[n].replace('\n', '').split('default')
            this_param = this_line[0].replace('param', '').replace(' ', '')

            if this_param in S_DICT_params_structure['parameter']:
                list_param.append(this_param)
                this_default_value = this_line[1].replace(':=', '').replace(' ', '')
                list_param_default_value.append(this_default_value)

                all_params_list_index = S_DICT_params_structure['parameter'].index(this_param)
                this_number_of_elements = S_DICT_params_structure['number_of_elements'][all_params_list_index]
                this_index_list = S_DICT_params_structure['index_list'][all_params_list_index]

                list_param_elements.append({})
                for k in range(this_number_of_elements):
                    list_param_elements[-1].update({this_index_list[k]: []})
                list_param_elements[-1].update({'value': []})

                inner_counter = 0
                reached_semicolon = False
                while reached_semicolon == False:
                    inner_counter += 1
                    this_line_inner = data_lines[n + inner_counter].replace('\n', '')

                    if str(this_line_inner) == ';':
                        reached_semicolon = True

                    if '[' in this_line_inner:
                        this_listable_inner_line = this_line_inner.replace('[', '').replace(']', '').replace(':', '').split(',')
                        usable_listable_inner_line = [r for r in this_listable_inner_line if str(this_listable_inner_line) != '*']
                        inferior_listable_inner_lines = []

                        reached_next_square_bracket = False
                        while reached_next_square_bracket == False:
                            inner_counter += 1
                            this_inferior_inner_line = data_lines[n + inner_counter].replace('\n', '').replace(':=', '')
                            if '[' in str(this_inferior_inner_line) or ';' in str(this_inferior_inner_line):
                                reached_next_square_bracket = True
                                inner_counter -= 1
                            else:
                                inferior_listable_inner_lines.append(this_inferior_inner_line.split(' '))

                        last_index_list = inferior_listable_inner_lines[0]
                        last_minus_one_index_lists = inferior_listable_inner_lines[1:]

                        for p in range(len(last_minus_one_index_lists)):
                            for v in range(len(last_index_list)):
                                for k in range(len(this_index_list) - 2):
                                    list_param_elements[-1][this_index_list[k]].append(usable_listable_inner_line[k])
                                list_param_elements[-1][this_index_list[k + 1]].append(last_minus_one_index_lists[p][0])
                                list_param_elements[-1][this_index_list[k + 2]].append(last_index_list[v])
                                list_param_elements[-1]['value'].append(last_minus_one_index_lists[p][v + 1])

                    else:
                        is_this_a_listable_inner_line = this_line_inner.split(' ')
                        if len(is_this_a_listable_inner_line) > 1:
                            inner_counter -= 1
                            inferior_listable_inner_lines = []
                            reached_next_semicolon = False

                            while reached_next_semicolon == False:
                                inner_counter += 1
                                this_inferior_inner_line = data_lines[n + inner_counter].replace('\n', '').replace(':=', '')
                                if this_inferior_inner_line == ';':
                                    reached_next_semicolon = True
                                    inner_counter -= 1
                                else:
                                    inferior_listable_inner_lines.append(this_inferior_inner_line.split(' '))

                            last_index_list = inferior_listable_inner_lines[0]
                            last_minus_one_index_lists = inferior_listable_inner_lines[1:]

                            for p in range(len(last_minus_one_index_lists)):
                                for v in range(len(last_index_list)):
                                    list_param_elements[-1][this_index_list[0]].append(last_minus_one_index_lists[p][0])
                                    list_param_elements[-1][this_index_list[1]].append(last_index_list[v])
                                    list_param_elements[-1]['value'].append(last_minus_one_index_lists[p][v + 1])

    return list_set, list_set_elements, list_param, list_param_default_value, list_param_elements


# ─────────────────────────────────────────────────────────────
# Helper: load structure + parse reference txt (done once)
# ─────────────────────────────────────────────────────────────
def initial_code():
    table1 = openpyxl.load_workbook(file_table1, data_only=True)
    sheet_sets_structure   = table1.worksheets[0]
    sheet_params_structure = table1.worksheets[1]
    sheet_vars_structure   = table1.worksheets[2]

    S_DICT_sets_structure = {'set': [], 'initial': [], 'number_of_elements': [], 'elements_list': []}
    for col in range(2, 11 + 2):
        cell_value_0 = sheet_sets_structure.cell(row=1, column=col).value
        cell_value_1 = sheet_sets_structure.cell(row=2, column=col).value
        cell_value_2 = sheet_sets_structure.cell(row=3, column=col).value
        S_DICT_sets_structure['set'].append(cell_value_0)
        S_DICT_sets_structure['initial'].append(cell_value_1)
        S_DICT_sets_structure['number_of_elements'].append(int(cell_value_2))
        element_number = int(cell_value_2)
        this_elements_list = []
        if element_number > 0:
            for n in range(1, element_number + 1):
                this_elements_list.append(sheet_sets_structure.cell(row=3 + n, column=col).value)
        S_DICT_sets_structure['elements_list'].append(this_elements_list)

    S_DICT_params_structure = {'category': [], 'parameter': [], 'number_of_elements': [], 'index_list': []}
    param_category_list = []
    for col in range(2, 30 + 2):
        cell_value_0 = sheet_params_structure.cell(row=1, column=col).value
        if str(cell_value_0) != '' and cell_value_0 is not None:
            param_category_list.append(cell_value_0)
        S_DICT_params_structure['category'].append(param_category_list[-1] if param_category_list else '')
        S_DICT_params_structure['parameter'].append(sheet_params_structure.cell(row=2, column=col).value)
        S_DICT_params_structure['number_of_elements'].append(int(sheet_params_structure.cell(row=3, column=col).value))
        index_number = int(sheet_params_structure.cell(row=3, column=col).value)
        this_index_list = []
        for n in range(1, index_number + 1):
            this_index_list.append(sheet_params_structure.cell(row=3 + n, column=col).value)
        S_DICT_params_structure['index_list'].append(this_index_list)

    S_DICT_vars_structure = {'category': [], 'variable': [], 'number_of_elements': [], 'index_list': []}
    var_category_list = []
    for col in range(2, 43 + 2):
        cell_value_0 = sheet_vars_structure.cell(row=1, column=col).value
        if str(cell_value_0) != '' and cell_value_0 is not None:
            var_category_list.append(cell_value_0)
        S_DICT_vars_structure['category'].append(var_category_list[-1] if var_category_list else '')
        S_DICT_vars_structure['variable'].append(sheet_vars_structure.cell(row=2, column=col).value)
        S_DICT_vars_structure['number_of_elements'].append(int(sheet_vars_structure.cell(row=3, column=col).value))
        index_number = int(sheet_vars_structure.cell(row=3, column=col).value)
        this_index_list = []
        for n in range(1, index_number + 1):
            this_index_list.append(sheet_vars_structure.cell(row=3 + n, column=col).value)
        S_DICT_vars_structure['index_list'].append(this_index_list)

    with open(file_txt) as data_BAU_txt:
        data_BAU_lines = data_BAU_txt.readlines()
    list_set_BAU, list_set_elements_BAU, list_param_BAU, list_param_default_value_BAU, list_param_elements_BAU = \
        listing_momani_input(data_BAU_lines, S_DICT_params_structure, S_DICT_sets_structure)

    return S_DICT_sets_structure, S_DICT_params_structure, list_param_BAU, list_param_default_value_BAU


# ─────────────────────────────────────────────────────────────
# Core: run one scenario end-to-end
# ─────────────────────────────────────────────────────────────
def run_scenario(sce, S_DICT_sets_structure, S_DICT_params_structure, list_param_BAU, list_param_default_value_BAU):
    t0 = time.time()
    print(f'\n{"="*60}')
    print(f'  Running CSV generation for scenario: {sce}')
    print(f'{"="*60}')

    file_name     = './2_Model/' + sce + '/ModeloEnergia_' + sce + '.xlsx'
    pre_file_name = './1_Parameters/' + sce + '/'
    base_year     = 2018

    # Read model structure
    struc_model = pd.read_excel(io=file_name, sheet_name='Sets_Energy')
    num_years   = struc_model['YEAR'][1]

    # ── Step 1: Excel sheets → CSV files ─────────────────────
    # OPTIMISATION: collect rows into a plain list of dicts, then
    # build the DataFrame once at the end — avoids O(n²) pd.concat copies.

    for sheet in SHEETS_LIST:
        df = pd.read_excel(io=file_name, sheet_name=sheet, header=1)

        parameter    = df['Parameter'].tolist()
        region       = df['REGION'].tolist()
        technology   = df['TECHNOLOGY'].tolist()
        fuel         = df['FUEL'].tolist()
        emission     = df['EMISSION'].tolist()
        mode         = df['MODE_OF_OPERATION'].tolist()
        timeslice    = df['TIMESLICE'].tolist()
        season       = df['SEASON'].tolist()
        daytype      = df['DAYTYPE'].tolist()
        dailybracket = df['DAILYTIMEBRACKET'].tolist()
        storage      = df['STORAGE'].tolist()
        value        = df['Value'].tolist()
        first_year_value = df[2018].tolist()

        rows = []  # accumulate dicts here instead of calling pd.concat each iteration

        has_all_years = all(v == v for v in first_year_value)  # NaN != NaN, so this detects nulls
        if has_all_years:
            for j in range(len(parameter)):
                for k in range(num_years):
                    year_count = 2018 + k
                    rows.append({
                        'PARAMETER':         parameter[j],
                        'Scenario':          'BAU',
                        'REGION':            region[j],
                        'TECHNOLOGY':        technology[j],
                        'FUEL':              fuel[j],
                        'EMISSION':          emission[j],
                        'MODE_OF_OPERATION': mode[j],
                        'YEAR':              str(year_count),
                        'TIMESLICE':         timeslice[j],
                        'SEASON':            season[j],
                        'DAYTYPE':           daytype[j],
                        'DAILYTIMEBRACKET':  dailybracket[j],
                        'STORAGE':           storage[j],
                        'Value':             df[year_count].iloc[j],
                    })
        else:
            for j in range(len(parameter)):
                rows.append({
                    'PARAMETER':         parameter[j],
                    'Scenario':          'BAU',
                    'REGION':            region[j],
                    'TECHNOLOGY':        technology[j],
                    'FUEL':              fuel[j],
                    'EMISSION':          emission[j],
                    'MODE_OF_OPERATION': mode[j],
                    'YEAR':              first_year_value[j],
                    'TIMESLICE':         timeslice[j],
                    'SEASON':            season[j],
                    'DAYTYPE':           daytype[j],
                    'DAILYTIMEBRACKET':  dailybracket[j],
                    'STORAGE':           storage[j],
                    'Value':             value[j],
                })

        df_param = pd.DataFrame(rows)  # single DataFrame construction — much faster

        # Fix truncated sheet names back to full parameter names
        csv_name = sheet
        if csv_name == 'TotalTechnologyAnnualActivityLo':
            csv_name = 'TotalTechnologyAnnualActivityLowerLimit'
        if csv_name == 'TotalTechnologyAnnualActivityUp':
            csv_name = 'TotalTechnologyAnnualActivityUpperLimit'
        if csv_name == 'TotalAnnualMaxCapacityInvestmen':
            csv_name = 'TotalAnnualMaxCapacityInvestment'
        if csv_name == 'TotalAnnualMinCapacityInvestmen':
            csv_name = 'TotalAnnualMinCapacityInvestment'

        df_param.to_csv(pre_file_name + csv_name + '.csv', index=None, header=True)
        print(f'  [{sce}] Saved: {csv_name}.csv')

    # ── Step 2: CSVs → data_energy.txt ───────────────────────
    header_indices = ['Scenario', 'Parameter', 'r', 't', 'f', 'e', 'm', 'l', 'y', 'ls', 'ld', 'lh', 's', 'value']

    g = open('./2_Model/' + sce + '/data_energy.txt', 'w+')
    g.write('###############\n#    Sets     #\n###############\n#\n')
    g.write('set DAILYTIMEBRACKET :=  ;\n')
    g.write('set DAYTYPE :=  ;\n')
    g.write('set SEASON :=  ;\n')
    g.write('set STORAGE :=  ;\n')

    for n1 in range(len(S_DICT_sets_structure['set'])):
        if S_DICT_sets_structure['number_of_elements'][n1] != 0:
            g.write('set ' + S_DICT_sets_structure['set'][n1] + ' := ')
            for n2 in range(S_DICT_sets_structure['number_of_elements'][n1]):
                if S_DICT_sets_structure['set'][n1] in ('YEAR', 'MODE_OF_OPERATION'):
                    g.write(str(int(S_DICT_sets_structure['elements_list'][n1][n2])) + ' ')
                else:
                    g.write(str(S_DICT_sets_structure['elements_list'][n1][n2]) + ' ')
            g.write(';\n')

    g.write('\n')
    g.write('#####################\n#    Parameters     #\n#####################\n#\n')

    for p in range(len(list_param_BAU)):
        this_param = list(list_param_BAU)[p]
        default_value_list_params_index = list_param_BAU.index(this_param)
        default_value = float(list_param_default_value_BAU[default_value_list_params_index].replace(':', ''))
        if default_value >= 0:
            default_value = int(default_value)

        this_param_index = S_DICT_params_structure['parameter'].index(this_param)
        this_param_keys  = S_DICT_params_structure['index_list'][this_param_index]
        file_name_csv    = pre_file_name + str(this_param) + '.csv'

        # Skip empty CSV files (parameter exists in reference but has no data for this scenario)
        if os.path.getsize(file_name_csv) == 0:
            continue
        try:
            df_param = pd.read_csv(file_name_csv, index_col=None, header=0)
        except pd.errors.EmptyDataError:
            continue

        if len(df_param) != 0:
            if len(this_param_keys) != 2:
                g.write('param ' + this_param + ' default ' + str(default_value) + ' :=\n')
            else:
                g.write('param ' + this_param + ' default ' + str(default_value) + ' :\n')

            # ── 2-index params ────────────────────────────────
            if len(this_param_keys) == 2:
                key_index_final = S_DICT_sets_structure['set'][S_DICT_sets_structure['initial'].index(this_param_keys[-1])]
                last_set_element = df_param[key_index_final]
                last_set_element_unique = []
                for u in range(len(last_set_element)):
                    if last_set_element[u] not in last_set_element_unique:
                        last_set_element_unique.append(last_set_element[u])
                for y in range(len(last_set_element_unique)):
                    g.write(str(last_set_element_unique[y]) + ' ')
                g.write(':=\n')

                key_index_secondtolast = S_DICT_sets_structure['set'][S_DICT_sets_structure['initial'].index(this_param_keys[-2])]
                second_last_set_element = df_param[key_index_secondtolast]
                second_last_set_element_unique = []
                for u in range(len(second_last_set_element)):
                    if second_last_set_element[u] not in second_last_set_element_unique:
                        second_last_set_element_unique.append(second_last_set_element[u])
                for s in range(len(second_last_set_element_unique)):
                    g.write(second_last_set_element_unique[s] + ' ')
                    key_index_secondtolast = S_DICT_sets_structure['set'][S_DICT_sets_structure['initial'].index(this_param_keys[-2])]
                    value_indices = [i for i, x in enumerate(df_param[key_index_secondtolast]) if x == str(second_last_set_element_unique[s])]
                    these_values = []
                    for val in range(len(value_indices)):
                        these_values.append(df_param['Value'][value_indices[val]])
                    for val in range(len(these_values)):
                        g.write(str(these_values[val]) + ' ')
                    g.write('\n')

            # ── 3-index params ────────────────────────────────
            if len(this_param_keys) == 3:
                this_set_element_unique_all = []
                for pkey in range(len(this_param_keys) - 2):
                    for i in range(2, len(header_indices) - 1):
                        if header_indices[i] == this_param_keys[pkey]:
                            header_name  = S_DICT_sets_structure['initial'].index(header_indices[i])
                            header_index = S_DICT_sets_structure['set'][header_name]
                            this_set_element = df_param[header_index]
                    this_set_element_unique_all.append(list(set(this_set_element)))

                this_set_element_unique_1 = deepcopy(this_set_element_unique_all[0])

                for n1 in range(len(this_set_element_unique_1)):
                    g.write('[' + str(this_set_element_unique_1[n1]) + ',*,*]:\n')
                    key_index_last = S_DICT_sets_structure['set'][S_DICT_sets_structure['initial'].index(this_param_keys[-1])]
                    last_set_element = df_param[key_index_last]
                    last_set_element_unique = []
                    for u in range(len(last_set_element)):
                        if last_set_element[u] not in last_set_element_unique:
                            last_set_element_unique.append(last_set_element[u])
                    for y in range(len(last_set_element_unique)):
                        g.write(str(last_set_element_unique[y]) + ' ')
                    g.write(':=\n')

                    key_index_secondtolast = S_DICT_sets_structure['set'][S_DICT_sets_structure['initial'].index(this_param_keys[-2])]
                    second_last_set_element = df_param[key_index_secondtolast]
                    second_last_set_element_unique = []
                    for u in range(len(second_last_set_element)):
                        if second_last_set_element[u] not in second_last_set_element_unique:
                            second_last_set_element_unique.append(second_last_set_element[u])

                    for s in range(len(second_last_set_element_unique)):
                        g.write(second_last_set_element_unique[s] + ' ')
                        key_index_first = S_DICT_sets_structure['set'][S_DICT_sets_structure['initial'].index(this_param_keys[0])]
                        value_indices_s  = [i for i, x in enumerate(df_param[key_index_secondtolast]) if x == str(second_last_set_element_unique[s])]
                        value_indices_n1 = [i for i, x in enumerate(df_param[key_index_first]) if x == str(this_set_element_unique_1[n1])]
                        r_index = set(value_indices_s) & set(value_indices_n1)
                        value_indices = list(r_index)
                        value_indices.sort()
                        these_values = []
                        for val in range(len(value_indices)):
                            these_values.append(df_param['Value'][value_indices[val]])
                        for val in range(len(these_values)):
                            g.write(str(these_values[val]) + ' ')
                        g.write('\n')

            # ── 4-index params ────────────────────────────────
            if len(this_param_keys) == 4:
                this_set_element_unique_all = []
                for pkey in range(len(this_param_keys) - 2):
                    for i in range(2, len(header_indices) - 1):
                        if header_indices[i] == this_param_keys[pkey]:
                            header_name  = S_DICT_sets_structure['initial'].index(header_indices[i])
                            header_index = S_DICT_sets_structure['set'][header_name]
                            this_set_element = df_param[header_index]
                            this_set_element_unique_all.append(list(set(this_set_element)))

                this_set_element_unique_1 = deepcopy(this_set_element_unique_all[0])
                this_set_element_unique_2 = deepcopy(this_set_element_unique_all[1])

                for n1 in range(len(this_set_element_unique_1)):
                    for n2 in range(len(this_set_element_unique_2)):
                        g.write('[' + str(this_set_element_unique_1[n1]) + ',' + str(this_set_element_unique_2[n2]) + ',*,*]:\n')
                        key_index_last = S_DICT_sets_structure['set'][S_DICT_sets_structure['initial'].index(this_param_keys[-1])]
                        last_set_element = df_param[key_index_last]
                        last_set_element_unique = []
                        for u in range(len(last_set_element)):
                            if last_set_element[u] not in last_set_element_unique:
                                last_set_element_unique.append(last_set_element[u])
                        for y in range(len(last_set_element_unique)):
                            g.write(str(last_set_element_unique[y]) + ' ')
                        g.write(':=\n')

                        key_index_secondtolast = S_DICT_sets_structure['set'][S_DICT_sets_structure['initial'].index(this_param_keys[-2])]
                        second_last_set_element = df_param[key_index_secondtolast]
                        second_last_set_element_unique = []
                        for u in range(len(second_last_set_element)):
                            if second_last_set_element[u] not in second_last_set_element_unique:
                                second_last_set_element_unique.append(second_last_set_element[u])

                        for s in range(len(second_last_set_element_unique)):
                            g.write(str(second_last_set_element_unique[s]) + ' ')
                            key_index_first  = S_DICT_sets_structure['set'][S_DICT_sets_structure['initial'].index(this_param_keys[0])]
                            key_index_second = S_DICT_sets_structure['set'][S_DICT_sets_structure['initial'].index(this_param_keys[1])]
                            value_indices_s  = [i for i, x in enumerate(df_param[key_index_secondtolast]) if x == str(second_last_set_element_unique[s])]
                            value_indices_n1 = [i for i, x in enumerate(df_param[key_index_first]) if x == str(this_set_element_unique_1[n1])]
                            value_indices_n2 = [i for i, x in enumerate(df_param[key_index_second]) if x == str(this_set_element_unique_2[n2])]
                            if this_param == 'VariableCost':
                                r_index = set(value_indices_n1) & set(value_indices_n2)
                            else:
                                r_index = set(value_indices_s) & set(value_indices_n1) & set(value_indices_n2)
                            value_indices = list(r_index)
                            value_indices.sort()
                            these_values = []
                            for val in range(len(value_indices)):
                                these_values.append(df_param['Value'][value_indices[val]])
                            for val in range(len(these_values)):
                                g.write(str(these_values[val]) + ' ')
                            g.write('\n')

            # ── 5-index params ────────────────────────────────
            if len(this_param_keys) == 5:
                techs = df_param['TECHNOLOGY']
                f_e   = df_param['EMISSION'] if this_param == 'EmissionActivityRatio' else df_param['FUEL']
                value = df_param['Value']
                for k in range(int(len(techs) / 33)):
                    index = int(33 * k)
                    g.write('[' + S_DICT_sets_structure['elements_list'][6][0] + ',' + str(techs[index]) + ',' + str(f_e[index]) + ',*,*]:\n')
                    for pp in range(S_DICT_sets_structure['number_of_elements'][0]):
                        g.write(str(base_year + pp))
                        if pp != (S_DICT_sets_structure['number_of_elements'][0] - 1):
                            g.write(' ')
                    g.write(':=\n')
                    g.write('1 ')
                    for pp in range(S_DICT_sets_structure['number_of_elements'][0]):
                        index_value = 33 * k + pp
                        g.write(str(value[index_value]) + ' ')
                    g.write(' \n')

            g.write(';\n\n')

    # Write default-value parameters (unchanged from original)
    g.write('param AccumulatedAnnualDemand default 0 :=\n;\n')
    g.write('param AnnualExogenousEmission default 0 :=\n;\n')
    g.write('param CapacityOfOneTechnologyUnit default 0 :=\n;\n')
    g.write('param CapitalCostStorage default 0 :=\n;\n')
    g.write('param Conversionld default 0 :=\n;\n')
    g.write('param Conversionlh default 0 :=\n;\n')
    g.write('param Conversionls default 0 :=\n;\n')
    g.write('param DaySplit default 0.00137 :=\n;\n')
    g.write('param DaysInDayType default 7 :=\n;\n')
    g.write('param DepreciationMethod default 1 :=\n;\n')
    g.write('param DiscountRate default 0.05 :=\n;\n')
    g.write('param MinStorageCharge default 0 :=\n;\n')
    g.write('param ModelPeriodEmissionLimit default 99999 :=\n;\n')
    g.write('param ModelPeriodExogenousEmission default 0 :=\n;\n')
    g.write('param OperationalLifeStorage default 1 :=\n;\n')
    g.write('param REMinProductionTarget default 0 :=\n;\n')
    g.write('param RETagFuel default 0 :=\n;\n')
    g.write('param RETagTechnology default 0 :=\n;\n')
    g.write('param ReserveMargin default 0 :=\n;\n')
    g.write('param ReserveMarginTagFuel default 0 :=\n;\n')
    g.write('param ReserveMarginTagTechnology default 0 :=\n;\n')
    g.write('param ResidualStorageCapacity default 0 :=\n;\n')
    g.write('param StorageLevelStart default 0 :=\n;\n')
    g.write('param StorageMaxChargeRate default 0 :=\n;\n')
    g.write('param StorageMaxDischargeRate default 0 :=\n;\n')
    g.write('param TechnologyFromStorage default 0 :=\n;\n')
    g.write('param TechnologyToStorage default 0 :=\n;\n')
    g.write('param TotalTechnologyModelPeriodActivityLowerLimit default 0 :=\n;\n')
    g.write('param TotalTechnologyModelPeriodActivityUpperLimit default 0 :=\n;\n')
    g.write('param TradeRoute default 0 :=\n;\n')
    g.write('param EmissionsPenalty default 0 :=\n;\n')
    g.write('param TotalAnnualMinCapacity default 0 :=\n;\n')
    g.write('param TotalAnnualMinCapacityInvestment default 0 :=\n;\n')
    #g.write('param TotalAnnualMaxCapacityInvestment default 9999999 :=\n;\n')
    #g.write('param TotalTechnologyAnnualActivityUpperLimit default 9999999 :=\n;\n')
    g.write('#\nend;\n')
    g.close()

    elapsed = time.time() - t0
    print(f'  [{sce}] Done in {elapsed:.1f}s')


# ─────────────────────────────────────────────────────────────
# Wrapper needed by multiprocessing (args arrive as a tuple)
# ─────────────────────────────────────────────────────────────
def run_scenario_star(args):
    return run_scenario(*args)


# ─────────────────────────────────────────────────────────────
# MAIN — each scenario reads its own Excel file independently.
# Structure is loaded once and shared across all runs.
# ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    total_start = time.time()
    print('Loading model structure (done once)...')
    S_DICT_sets_structure, S_DICT_params_structure, list_param_BAU, list_param_default_value_BAU = initial_code()

    for sce in SCENARIOS:
        run_scenario(sce, S_DICT_sets_structure, S_DICT_params_structure, list_param_BAU, list_param_default_value_BAU)

    total_elapsed = time.time() - total_start
    print(f'\n{"="*60}')
    print(f'  All scenarios complete: {SCENARIOS}')
    print(f'  Total wall-clock time: {total_elapsed:.1f}s')
    print(f'{"="*60}')