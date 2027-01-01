# geodata-bootcamp
## Quick links
- [ About](#about)

- [ Installation](#installation)

- [ Repository structure](#repository-structure)

- [ Known issues](#known-issues)

### About
In short, this repo is here for two reasons:

- I wanted to relearn to work with geo data (this repo is technically going thru tutorials outlined [here](https://discourse.pangeo.io/t/new-to-pangeo-a-quickstart-guide-for-data-analysts-and-engineers/2900))
- I've worked in the industry for the last 15ish years, so I don't have access to 99% of the code that I have written. This repo would allow people to see a small example of my code in action.

If you want to know more details:

The original idea was just to have a bunch of neat notebooks. However about 2 minutes into the first piece of homework I discovered the link the dataset had expired and I'd have to look for alternative soruces. After some research I found most of the data needed is available via earthaccess. Most of them needed some sort of preprocessing to be usable, so it would make sense to create a dataset-agnostic data processing pipeline, and leave notebooks for what they were made for -- data visualization and exploration.

I am adding the functionality/refactoring as I go through the tasks, and the same goes for discovering [issues](#known-issues).

The intent behind the repo overall is to show how I would go about organizing and writing code in a production setup, with the caveat that production codebases of course come bigger in scale and size. That being said, I try my best to adhere to the production standards in terms of code quality and dev practices.

Currently the repository is still actively updated.

Next on the list:
- ~~achieving a reasonable test coverage~~
- ~~adding a cli~~
- finishing assignments
- dig deeper into dask + parallel processing and add parallel processing capabilities here (going with [dask-cookbook](https://github.com/ProjectPythia/dask-cookbook/tree/main/notebooks) and [NCAR dask HPC best practices](https://github.com/NCAR/dask-tutorial) for this)
- fix data issues in assignment 2

### Installation

#### Prerequisites
- [git](https://git-scm.com/)
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which manages the virtual environment and dependencies
- Python 3.14 or newer (uv can download it for you)

#### Clone and install
```bash
git clone https://github.com/ogglgabizzell/geodata-bootcamp.git
cd geodata-bootcamp
uv sync
```
This creates `.venv` with the runtime and dev dependencies, and installs `data_processing` so that notebooks can import it.

#### Earthdata account
1. Create a free account at https://urs.earthdata.nasa.gov
2. Make your credentials available to `earthaccess` in one of these ways:
   - a `~/.netrc` file (works for both the CLI and notebooks):
     ```
     machine urs.earthdata.nasa.gov login <username> password <password>
     ```
   - the `EARTHDATA_USERNAME` and `EARTHDATA_PASSWORD` environment variables. The CLI also reads them from a `.env` file in the repo root (ignored by git).

#### Authorize data providers (once per account)
Some datasets require approval before you can download them.

1. Log in and go to Applications > Authorized Apps > Approve More Applications.
2. Approve the apps below, and accept any pending EULAs in your profile.

| Dataset | App to approve |
|---------|----------------|
| `gpcp`  | NASA GESDISC DATA ARCHIVE |

#### Fetch and preprocess data
```bash
uv run python main.py ceres
```
Available datasets are `ceres`, `avhrr` and `gpcp`, as defined in `config.yaml`. Raw files go to `data/raw`, processed files to `data/subsetted` (override the latter with `--out-dir`). Both steps are cached, so reruns skip work already done.

Note that `avhrr` is thousands of daily files, so expect the first run to take a while and use a fair amount of disk space.

#### Run the notebooks
```bash
uv run jupyter lab
```
Open a notebook under `assignments/`. The notebooks call the pipeline themselves, so fetching data beforehand is optional.

#### Development
```bash
uv run pre-commit install          # set up git hooks (ruff, whitespace, notebook output stripping)
uv run pre-commit run --all-files  # run all checks
uv run pytest                      # run tests
```
CI runs the checks and tests on every push and pull request.

### Repository structure
```
geodata-bootcamp/
├── assignments/
│   ├── xarray_fundamentals/
│   │   └── basic_xarray.ipynb   # assignment 1: CERES radiation data
│   └── more_xarray/
│       └── more_xarray.ipynb    # assignment 2: ENSO (AVHRR SST, GPCP precipitation)
├── data_processing/
│   ├── loader.py                # search and download from Earthdata
│   ├── processor.py             # normalize, subset, aggregate
│   ├── pipeline.py              # ties loading, processing and caching together
│   ├── utils/
│   │   ├── utils.py             # auth, config, file I/O helpers
│   │   └── exceptions.py        # custom exceptions
│   └── tests/                   # pytest suite
├── .github/workflows/ci.yml     # CI: pre-commit and tests
├── main.py                      # command line entry point
├── config.yaml                  # dataset definitions and data paths
├── pyproject.toml               # project metadata, dependencies, ruff settings
├── uv.lock                      # locked dependency versions
└── .pre-commit-config.yaml      # git hook definitions
```
The `data/` directory is created on first run and is not tracked by git.

### Known issues
1. I have somehow missed that avhrr dataset only goes back to 2016 so tasks 1 and 2 in more_xarray.ipynb work w truncated data and the plots are not as impressive as they should be.
2. non sst vars should be dropped in avhrr before any other preprocessing happens
