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

The original idea was just to have a bunch of neat notebooks. However about 2 minutes into the first piece of homework I discovered the link the dataset had expired and I'd have to look for alternative soruces. After some research I decided to emulate the missing datasets w data avaiable via earthaccess. Most of them needed some sort of preprocessing to be usable, so I decided to create a dataset-agnostic data processing pipeline, and leave notebooks for what they were made for -- data visualization and exploration.

I am adding the functionality/refactoring as I go through the tasks, and the same goes for discovering issues. Known problems

The intent behind the repo overall is to mimick production setup, with the caveat that production codebases of course come bigger in scale and size. That being said, I try my best to adhere to the production standards in terms of code quality and dev practices.

Currently the repository is still actively updated.

Next on the list:
- ~~achieving a reasonable test coverage~~
- ~~adding a cli~~
- finishing assignments
- dig deeper into dask + parallel processing + data size scaling
- fix data issues in assignment 2

### Installation

#### Earthdata account
1. Create a free account at https://urs.earthdata.nasa.gov
2. Make your credentials available to `earthaccess` (a `~/.netrc` file, or the
   `EARTHDATA_USERNAME` and `EARTHDATA_PASSWORD` environment variables).

#### Authorize data providers (once per account)
Some datasets require approval before you can download them.

1. Log in and go to Applications > Authorized Apps > Approve More Applications.
2. Approve the apps below, and accept any pending EULAs in your profile.

| Dataset | App to approve |
|---------|----------------|
| `gpcp`  | NASA GESDISC DATA ARCHIVE |


### Repository structure
TODO

### Known issues
1. I have somehow missed that avhrr dataset only goes back to 2016 so tasks 1 and 2 in more_xarray.ipynb work w truncated data and the plots are not as impressive as they should be.
